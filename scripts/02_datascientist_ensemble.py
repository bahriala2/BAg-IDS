#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AgBC-IDS  |  Layer 2 -- Agent Data Scientist
============================================
Ensemble multi-modeles + Conscious Weighted Consensus (Pondere) + XAI (SHAP).

Charge tes modeles natifs :
  - Random Forest      (signature-based)        -> rf_model.pkl  (joblib)
  - LSTM               (anomalie sequentielle)  -> lstm_model.h5 (Keras)
  - Autoencoder        (zero-day)               -> ae_model.h5   (Keras)

Consensus pondere (papier) :
    Decision = argmax_c  sum_m ( w_m * P(c | x, M_m) )
    avec      w_m = prec_m / sum_k prec_k
ou prec_m est la precision historique de chaque modele (fichier weights.json,
recalibre par le feedback de la Couche 4).

XAI : SHAP sur le Random Forest (interpretable, rapide) -> top features
      contributives, transmises ensuite au LLM (couche semantique) pour
      generer une explication en langage naturel.

IMPORTANT : ce script est appele par n8n via Execute Command. Il tourne dans
TON environnement Python local (Windows) ou TensorFlow/Keras/sklearn sont
installes. Les flux suspects arrivent sur stdin (sortie de L1 Sentinelle).

Entree  stdin : { "suspects": [ {feature:val,...}, ... ], ... }
Sortie stdout : { "decisions": [ {decision, confidence, votes, weights,
                                  shap_top, evidence_hash}, ... ] }

Robustesse : si un modele est absent, le script continue avec les modeles
disponibles (quorum verifie en L3). Aucune dependance n'est obligatoire pour
faire tourner la demo en mode SIMULATION (--simulate).
"""

import sys
import json
import argparse
import os
import hashlib

# ---- chargement paresseux des libs lourdes (pour permettre --simulate) ----
def _try_import_numpy():
    try:
        import numpy as np
        return np
    except ImportError:
        return None


# Categories d'attaque CICIDS-2017 (alignees sur le dataset)
ATTACK_CLASSES = [
    "BENIGN", "DoS", "DDoS", "PortScan", "BruteForce",
    "WebAttack", "Botnet", "Infiltration"
]

DEFAULT_WEIGHTS = {"rf": 0.40, "lstm": 0.35, "autoencoder": 0.25}


def load_weights(path):
    """Poids de precision historique des modeles (recalibres par L4)."""
    if path and os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            w = json.load(f)
    else:
        w = dict(DEFAULT_WEIGHTS)
    # normalisation w_m = prec_m / sum prec_k
    total = sum(w.values()) or 1.0
    return {k: v / total for k, v in w.items()}


def read_suspects():
    raw = sys.stdin.read().strip()
    if not raw:
        return []
    payload = json.loads(raw)
    if isinstance(payload, dict):
        return payload.get("suspects", [])
    if isinstance(payload, list):
        return payload
    return []


def feature_vector(row, feature_order):
    """Construit le vecteur numerique ordonne attendu par les modeles."""
    np = _try_import_numpy()
    vals = []
    for f in feature_order:
        v = row.get(f, 0.0)
        try:
            vals.append(float(v))
        except (ValueError, TypeError):
            vals.append(0.0)
    if np is not None:
        return np.array(vals, dtype="float32").reshape(1, -1)
    return [vals]


def evidence_hash(row):
    """SHA-256 du vecteur d'evidence (papier : preuve cryptographique)."""
    payload = json.dumps(row, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


# --------------------------------------------------------------------------
#  MODE SIMULATION  (aucun modele requis -> demo immediate / tests n8n)
# --------------------------------------------------------------------------
def simulate_scores(row):
    """Genere des probabilites pseudo-realistes a partir du deviation_score.
    Permet de tester tout le pipeline n8n SANS les .h5."""
    import random
    seed = int(evidence_hash(row)[:8], 16)
    random.seed(seed)
    dev = row.get("_deviation_score") or random.uniform(5, 40)
    malicious = min(0.99, 0.30 + dev / 60.0)

    def distrib(mal):
        # repartit la masse "malveillante" sur une classe d'attaque
        atk = random.choice(ATTACK_CLASSES[1:])
        d = {c: 0.0 for c in ATTACK_CLASSES}
        d["BENIGN"] = round(1 - mal, 4)
        d[atk] = round(mal, 4)
        return d

    rf = distrib(malicious)
    lstm = distrib(min(0.99, malicious + random.uniform(-0.1, 0.1)))
    ae_err = round(min(0.99, malicious + random.uniform(-0.05, 0.15)), 4)
    return rf, lstm, ae_err


# --------------------------------------------------------------------------
#  MODE REEL  (charge tes modeles)
# --------------------------------------------------------------------------
class ModelBundle:
    def __init__(self, modeldir):
        self.modeldir = modeldir
        self.rf = None
        self.lstm = None
        self.ae = None
        self.scaler = None
        self.shap_explainer = None
        self.feature_order = None
        self._load()

    def _load(self):
        # feature order
        fo_path = os.path.join(self.modeldir, "feature_order.json")
        if os.path.exists(fo_path):
            with open(fo_path, "r", encoding="utf-8") as f:
                self.feature_order = json.load(f)
        # RF (joblib)
        try:
            import joblib
            rf_path = os.path.join(self.modeldir, "rf_model.pkl")
            if os.path.exists(rf_path):
                self.rf = joblib.load(rf_path)
            sc_path = os.path.join(self.modeldir, "scaler.pkl")
            if os.path.exists(sc_path):
                self.scaler = joblib.load(sc_path)
        except Exception as e:
            sys.stderr.write(f"[warn] RF load: {e}\n")
        # Keras LSTM + AE
        try:
            from tensorflow.keras.models import load_model
            lstm_path = os.path.join(self.modeldir, "lstm_model.h5")
            if os.path.exists(lstm_path):
                self.lstm = load_model(lstm_path, compile=False)
            ae_path = os.path.join(self.modeldir, "ae_model.h5")
            if os.path.exists(ae_path):
                self.ae = load_model(ae_path, compile=False)
        except Exception as e:
            sys.stderr.write(f"[warn] Keras load: {e}\n")
        # SHAP explainer sur RF
        try:
            import shap
            if self.rf is not None:
                self.shap_explainer = shap.TreeExplainer(self.rf)
        except Exception as e:
            sys.stderr.write(f"[warn] SHAP init: {e}\n")

    def score(self, row):
        np = _try_import_numpy()
        fo = self.feature_order or [k for k, v in row.items()
                                    if isinstance(v, (int, float))]
        x = feature_vector(row, fo)
        if self.scaler is not None:
            try:
                x = self.scaler.transform(x)
            except Exception:
                pass

        rf_probs = {c: 0.0 for c in ATTACK_CLASSES}
        lstm_probs = {c: 0.0 for c in ATTACK_CLASSES}
        ae_err = None
        shap_top = []

        # RF
        if self.rf is not None:
            try:
                proba = self.rf.predict_proba(x)[0]
                classes = list(getattr(self.rf, "classes_", range(len(proba))))
                for c, p in zip(classes, proba):
                    key = str(c) if str(c) in rf_probs else ATTACK_CLASSES[
                        min(int(c) if str(c).isdigit() else 0,
                            len(ATTACK_CLASSES) - 1)]
                    rf_probs[key] = float(p)
            except Exception as e:
                sys.stderr.write(f"[warn] RF predict: {e}\n")

        # SHAP (XAI)
        if self.shap_explainer is not None and np is not None:
            try:
                sv = self.shap_explainer.shap_values(x)
                arr = sv[1] if isinstance(sv, list) and len(sv) > 1 else sv
                arr = np.array(arr).reshape(-1)
                idx = np.argsort(np.abs(arr))[::-1][:5]
                shap_top = [{"feature": fo[i], "shap": round(float(arr[i]), 4)}
                            for i in idx if i < len(fo)]
            except Exception as e:
                sys.stderr.write(f"[warn] SHAP: {e}\n")

        # LSTM
        if self.lstm is not None:
            try:
                xs = x.reshape((x.shape[0], 1, x.shape[1]))
                out = self.lstm.predict(xs, verbose=0)[0]
                for i, p in enumerate(out):
                    if i < len(ATTACK_CLASSES):
                        lstm_probs[ATTACK_CLASSES[i]] = float(p)
            except Exception as e:
                sys.stderr.write(f"[warn] LSTM predict: {e}\n")

        # Autoencoder (erreur de reconstruction normalisee)
        if self.ae is not None:
            try:
                recon = self.ae.predict(x, verbose=0)
                ae_err = float(((x - recon) ** 2).mean())
            except Exception as e:
                sys.stderr.write(f"[warn] AE predict: {e}\n")

        return rf_probs, lstm_probs, ae_err, shap_top


def weighted_consensus(rf_probs, lstm_probs, ae_err, weights):
    """Conscious Weighted Consensus : agrege les votes ponderes.
    L'autoencoder vote BENIGN/anomalie via son erreur normalisee."""
    agg = {c: 0.0 for c in ATTACK_CLASSES}
    w_rf = weights.get("rf", 0.0)
    w_lstm = weights.get("lstm", 0.0)
    w_ae = weights.get("autoencoder", 0.0)

    for c in ATTACK_CLASSES:
        agg[c] += w_rf * rf_probs.get(c, 0.0)
        agg[c] += w_lstm * lstm_probs.get(c, 0.0)

    # AE : pas de classe -> contribue a "anomalie generique"
    if ae_err is not None:
        ae_anomaly = min(1.0, ae_err)  # supposer deja normalise [0,1]
        # repartit sur non-BENIGN proportionnellement a l'agregat courant
        non_benign = {c: agg[c] for c in ATTACK_CLASSES if c != "BENIGN"}
        s = sum(non_benign.values()) or 1.0
        for c in non_benign:
            agg[c] += w_ae * ae_anomaly * (non_benign[c] / s)
        agg["BENIGN"] += w_ae * (1 - ae_anomaly)

    decision = max(agg, key=agg.get)
    confidence = round(agg[decision], 4)
    n_models = sum(1 for x in (rf_probs, lstm_probs, ae_err) if x)
    return decision, confidence, agg, n_models


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modeldir", default="models")
    ap.add_argument("--weights", default="weights.json")
    ap.add_argument("--simulate", action="store_true",
                    help="Mode demo sans modeles (.h5 non requis)")
    args = ap.parse_args()

    weights = load_weights(args.weights)
    suspects = read_suspects()

    bundle = None
    if not args.simulate:
        bundle = ModelBundle(args.modeldir)
        # si rien n'a charge, bascule auto en simulation
        if not any([bundle.rf, bundle.lstm, bundle.ae]):
            sys.stderr.write("[info] aucun modele charge -> simulation\n")
            args.simulate = True

    decisions = []
    for row in suspects:
        if args.simulate:
            rf_p, lstm_p, ae_e = simulate_scores(row)
            shap_top = sorted(
                [{"feature": k, "shap": round(abs(float(v)) / 10, 4)}
                 for k, v in row.items()
                 if isinstance(v, (int, float)) and not isinstance(v, bool)],
                key=lambda d: d["shap"], reverse=True)[:5]
        else:
            rf_p, lstm_p, ae_e, shap_top = bundle.score(row)

        decision, conf, agg, n_models = weighted_consensus(
            rf_p, lstm_p, ae_e, weights)

        decisions.append({
            "decision": decision,
            "confidence": conf,
            "is_attack": decision != "BENIGN",
            "n_models_voting": n_models,
            "votes": {
                "rf": rf_p, "lstm": lstm_p, "autoencoder_error": ae_e,
            },
            "weights": weights,
            "aggregate": {k: round(v, 4) for k, v in agg.items()},
            "shap_top": shap_top,
            "evidence_hash": evidence_hash(row),
            "src_ip": row.get("Source IP") or row.get("src_ip") or "unknown",
            "dst_ip": row.get("Destination IP") or row.get("dst_ip") or "unknown",
        })

    result = {
        "agent": "Data Scientist",
        "layer": 2,
        "mode": "simulation" if args.simulate else "real",
        "decisions": decisions,
        "count": len(decisions),
    }
    sys.stdout.write(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
