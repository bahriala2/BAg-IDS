# AgBC-IDS — Guide d'installation et d'utilisation

**Système de détection d'intrusions agentique à base de blockchain (n8n)**
Architecture à 4 couches / 4 agents, fidèle au papier *BAg-IDS*.

---

## 1. Vue d'ensemble

Le système orchestre quatre agents via n8n, chacun porté par un script Python local exécuté par n8n :

| Couche | Agent | Script | Rôle |
|--------|-------|--------|------|
| L1 | **Sentinelle** | `01_sentinelle_filter.py` | Ingestion CSV/NFStream + filtrage baseline (>2.5σ sur ≥5 features) |
| L2 | **Data Scientist** | `02_datascientist_ensemble.py` | Ensemble RF + LSTM + Autoencoder + Consensus pondéré + SHAP (XAI) |
| L3 | **Notaire** | `03_notaire_blockchain.py` | `validateVote()` + endossement BFT + registre immuable (mock → Fabric) |
| L4 | **Exécuteur** | `04_executeur_response.py` | Réponse graduée Tier 1→4 (rate-limit / block / VLAN / escalade) |

Le **LLM (Ollama/LMStudio)** est appelé entre L2 et L3 pour l'enrichissement sémantique et la traduction du XAI en langage naturel.

Sorties : **Telegram + Email + journal dashboard**.

```
CSV ─▶ L1 Sentinelle ─▶ L2 Data Scientist ─▶ LLM XAI ─▶ Fusion
                                                          │
   Telegram ◀─┐                                           ▼
   Email    ◀─┼── IF action requise ◀─ L4 Exécuteur ◀─ L3 Notaire
   Dashboard◀─┘
```

---

## 2. Prérequis

1. **Python 3.10+** installé sur la machine Windows, accessible en ligne de commande (`python --version`).
2. **n8n** installé (Docker, npm ou Desktop).
3. Tes modèles entraînés dans `C:\agbc-ids\models\` :
   - `rf_model.pkl` (joblib) + `scaler.pkl` (optionnel)
   - `lstm_model.h5` (Keras)
   - `ae_model.h5` (Keras)
   - `feature_order.json` — **la liste ordonnée des features** attendues par les modèles
4. (Optionnel mais recommandé) **Ollama** ou **LM Studio** lancé localement.

### Dépendances Python

```bash
pip install scikit-learn tensorflow joblib shap numpy
```

> Le système fonctionne **sans aucune dépendance** en mode `--simulate` (idéal pour valider le workflow avant de brancher les vrais modèles).

---

## 3. Installation des fichiers

Décompresse l'archive et place le dossier en `C:\agbc-ids\` :

```
C:\agbc-ids\
├── scripts\
│   ├── 01_sentinelle_filter.py
│   ├── 02_datascientist_ensemble.py
│   ├── 03_notaire_blockchain.py
│   ├── 04_executeur_response.py
│   └── make_baseline.py
├── data\
│   ├── demo_flows.csv
│   ├── baseline.json
│   └── weights.json
├── models\              ← tes .h5 / .pkl ici
├── logs\                ← registre + événements dashboard (créés à l'exécution)
└── n8n_workflow_agbc_ids.json
```

> Si tu installes ailleurs que `C:\agbc-ids\`, modifie la variable `SCRIPTS` en haut de `build_workflow.py` et régénère le workflow, **ou** édite directement les chemins dans les nœuds n8n.

---

## 4. Réglage CRITIQUE de n8n (nœuds Code)

Par défaut, n8n **bloque** `require()` des modules natifs (`child_process`, `fs`) dans les nœuds Code. Les nœuds L1–L4 en ont besoin pour appeler Python. Active-les via variable d'environnement :

**Docker** (`docker-compose.yml` ou `docker run`) :
```yaml
environment:
  - NODE_FUNCTION_ALLOW_BUILTIN=child_process,fs
  - NODE_FUNCTION_ALLOW_EXTERNAL=*
```

**npm / Desktop** (PowerShell, avant de lancer n8n) :
```powershell
$env:NODE_FUNCTION_ALLOW_BUILTIN="child_process,fs"
$env:NODE_FUNCTION_ALLOW_EXTERNAL="*"
n8n start
```

Sans ce réglage, les nœuds Python renverront une erreur `Cannot find module 'child_process'`.

---

## 5. Import du workflow

1. Ouvre n8n → coin supérieur droit → **⋮ (trois points)** → **Import from File**.
2. Sélectionne `n8n_workflow_agbc_ids.json`.
3. Le canvas affiche les 12 nœuds connectés.

---

## 6. Configuration des credentials

| Nœud | À configurer |
|------|--------------|
| 📱 Alerte Telegram | Credential *Telegram API* (token du bot) + variable d'env `TELEGRAM_CHAT_ID` |
| 📧 Alerte Email | Credential *SMTP* + variable d'env `ALERT_EMAIL` |
| 💬 LLM XAI | URL Ollama (`http://localhost:11434/api/generate`) ou LM Studio (`http://localhost:1234/v1/chat/completions`) |

Variables d'environnement (PowerShell) :
```powershell
$env:TELEGRAM_CHAT_ID="123456789"
$env:ALERT_EMAIL="toi@exemple.com"
```

> Le nœud LLM a `continueOnFail` activé : si Ollama est éteint, le pipeline continue sans la narration.

---

## 7. Premier test (mode simulation)

Tu peux valider toute la chaîne **sans tes modèles** :

1. Ouvre le nœud **🧠 L2 Data Scientist**, dans la commande ajoute `--simulate`.
2. Clique **Execute Workflow** (bouton ▶).
3. Vérifie : chaque nœud devient vert ; le nœud **🛡️ L4 Exécuteur** liste les actions par tier ; `logs\ledger.jsonl` contient les blocs.

### Test en ligne de commande (hors n8n)

```bash
cd C:\agbc-ids\scripts
type ..\data\demo_flows.csv | python 01_sentinelle_filter.py --baseline ..\data\baseline.json --csv ..\data\demo_flows.csv | python 02_datascientist_ensemble.py --simulate | python 03_notaire_blockchain.py --mode mock --ledger ..\logs\ledger.jsonl --threshold 0.4 | python 04_executeur_response.py
```

---

## 8. Passage aux vrais modèles

1. Place `rf_model.pkl`, `lstm_model.h5`, `ae_model.h5`, `feature_order.json` dans `models\`.
2. Génère la baseline depuis un échantillon de trafic **légitime** CICIDS :
   ```bash
   python make_baseline.py --csv benign_sample.csv --label-col Label --benign BENIGN --out ..\data\baseline.json
   ```
3. Retire `--simulate` du nœud L2.
4. Ajuste les poids initiaux dans `data\weights.json` (ex. précision macro de chaque modèle).

---

## 9. Passage à Hyperledger Fabric (phase suivante)

Le nœud **⛓️ L3 Notaire** bascule de `mock` à `fabric` **sans changer le workflow** :

1. Déploie ta passerelle Fabric Gateway REST exposant `POST /invoke`.
2. Dans le nœud L3, change la commande : `--mode fabric --fabric-url http://localhost:8801`.
3. Le chaincode `validateVote(votes)` doit vérifier les 3 conditions : quorum ≥2/3, confiance ≥0.70, intégrité du hash.

L'interface des deux modes est identique (mêmes entrées/sorties).

---

## 10. Réglages utiles

| Paramètre | Où | Défaut | Effet |
|-----------|-----|--------|-------|
| `--sigma` | L1 | 2.5 | Seuil de déviation statistique |
| `--minfeat` | L1 | 5 | Nb min de features déviantes |
| `--threshold` | L3 | 0.70 | Seuil de confiance pour certification |
| `--quorum` | L3 | 2 | Nb min de modèles votants |
| `--auto-execute` | L4 | (off) | Exécute réellement les Tier 1–3 (Tier 4 reste manuel) |

> **Sécurité** : par défaut L4 est en **dry-run** (aucune action réseau réelle). N'active `--auto-execute` qu'après avoir branché et testé tes intégrations Firewall/Switch.

---

## 11. Human-in-the-loop (Tier 4)

Les actions Tier 4 (critique) ont `requires_approval: true`. Pour la conformité « responsible AI » du papier, ajoute un nœud **Wait** (mode *On Webhook / Approval*) avant toute exécution Tier 4, afin qu'un opérateur valide manuellement. La démo actuelle se contente de signaler ces cas (`n_critical_pending`).

---

## 12. Prochaines étapes

- ✅ Workflow fonctionnel (cette livraison)
- ⏭️ Interface web : KPIs + dashboard temps réel (lit `logs\dashboard_events.jsonl` et `logs\ledger.jsonl`)
- ⏭️ Réécriture de l'article pour soumission journal Q1

---

*AgBC-IDS — M. A. E. Bahri, ISITCom, Université de Sousse.*
