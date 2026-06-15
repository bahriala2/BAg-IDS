#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AgBC-IDS | Generateur de dashboard HTML autonome
================================================
Lit logs/ledger.jsonl (registre blockchain) et logs/dashboard_events.jsonl
(evenements L4) puis genere un fichier dashboard.html autonome avec KPIs et
graphiques (Chart.js via CDN). Double-clic sur le HTML pour le consulter.

Usage :
    python make_dashboard.py
    python make_dashboard.py --logs ../logs --out ../dashboard/dashboard.html
"""
import json
import os
import argparse
from collections import Counter, defaultdict


def read_jsonl(path):
    rows = []
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        rows.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass
    return rows


def verify_chain(ledger):
    """Verifie l'integrite du chainage prev_hash <-> block_hash."""
    prev = "0" * 64
    broken = 0
    for b in ledger:
        if b.get("prev_hash") != prev:
            broken += 1
        prev = b.get("block_hash", prev)
    return {"total": len(ledger), "broken_links": broken,
            "intact": broken == 0}


def compute_kpis(ledger, events):
    by_class = Counter(b.get("decision", "?") for b in ledger)
    by_tier = Counter()
    tier_names = {}
    confidences = []
    approvals = 0

    src = events if events else ledger
    for e in src:
        if "tier" in e:
            by_tier[e["tier"]] += 1
            tier_names[e["tier"]] = e.get("tier_name", f"Tier {e['tier']}")
            if e.get("requires_approval"):
                approvals += 1
        c = e.get("confidence")
        if isinstance(c, (int, float)):
            confidences.append(c)

    if not confidences:
        confidences = [b.get("confidence", 0) for b in ledger
                       if isinstance(b.get("confidence"), (int, float))]

    avg_conf = round(sum(confidences) / len(confidences), 4) if confidences else 0

    # repartition des modeles votants (depuis votes_weights)
    weights_seen = defaultdict(float)
    wcount = 0
    for b in ledger:
        vw = b.get("votes_weights") or {}
        for k, v in vw.items():
            try:
                weights_seen[k] += float(v)
                wcount += 1
            except (ValueError, TypeError):
                pass
    avg_weights = {k: round(v / (wcount / max(1, len(weights_seen))), 4)
                   for k, v in weights_seen.items()} if weights_seen else {}

    return {
        "by_class": dict(by_class),
        "by_tier": {tier_names.get(t, f"Tier {t}"): n
                    for t, n in sorted(by_tier.items())},
        "avg_confidence": avg_conf,
        "n_confidences": len(confidences),
        "approvals_pending": approvals,
        "avg_weights": avg_weights,
        "total_detections": len(ledger),
    }


def build_html(kpis, chain, ledger, events):
    """Construit le HTML autonome. Donnees injectees en JSON."""
    data = {
        "kpis": kpis,
        "chain": chain,
        "ledger": ledger[-50:],   # 50 derniers blocs
        "events": (events or [])[-50:],
    }
    data_json = json.dumps(data, ensure_ascii=False)
    # Template ci-dessous (placeholder __DATA__ remplace).
    return HTML_TEMPLATE.replace("__DATA__", data_json)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--logs", default="../logs")
    ap.add_argument("--out", default="../dashboard/dashboard.html")
    args = ap.parse_args()

    ledger = read_jsonl(os.path.join(args.logs, "ledger.jsonl"))
    events = read_jsonl(os.path.join(args.logs, "dashboard_events.jsonl"))

    kpis = compute_kpis(ledger, events)
    chain = verify_chain(ledger)
    html = build_html(kpis, chain, ledger, events)

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(html)

    # Copie de Chart.js en local (autonome, hors-ligne) si present a cote du script
    out_dir = os.path.dirname(args.out) or "."
    chart_dst = os.path.join(out_dir, "chart.umd.js")
    if not os.path.exists(chart_dst):
        here = os.path.dirname(os.path.abspath(__file__))
        chart_src = os.path.join(here, "chart.umd.js")
        if os.path.exists(chart_src):
            import shutil
            shutil.copy(chart_src, chart_dst)
            print(f"  Chart.js copie -> {chart_dst}")
        else:
            print("  [!] chart.umd.js introuvable a cote du script "
                  "(le dashboard utilisera le CDN si dispo).")

    print(f"Dashboard genere : {args.out}")
    print(f"  Detections: {kpis['total_detections']} | "
          f"Chaine intacte: {chain['intact']} | "
          f"Confiance moy: {kpis['avg_confidence']}")


# Le template HTML est defini dans un module separe pour la lisibilite.
from dashboard_template import HTML_TEMPLATE  # noqa: E402

if __name__ == "__main__":
    main()
