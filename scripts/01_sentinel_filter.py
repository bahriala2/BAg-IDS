#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AgBC-IDS  |  Layer 1 -- Agent Sentinelle
========================================
Perception-Reasoning-Planning-Action (PRPA) cycle, phase Perception+Reasoning.

Role : ingestion d'un flux (CSV pour la demo, NFStream plus tard) et filtrage
       par baseline comportementale. Un flux est marque "suspect" s'il devie
       de plus de SIGMA_THRESHOLD ecarts-types sur au moins MIN_DEVIANT_FEATURES
       features composites (conforme au papier : >2.5 sigma sur >=5 features).

Entree  : stdin JSON  -> { "rows": [ {feature: val, ...}, ... ] }
          ou argument --csv chemin/vers/flux.csv
Sortie  : stdout JSON -> { "suspects": [ {..., "_deviation_score": x,
                                          "_deviant_features": [...]} ],
                           "stats": {...} }

Usage n8n (Execute Command) :
    python 01_sentinelle_filter.py --baseline baseline.json
    (le JSON des flux arrive sur stdin)
"""

import sys
import json
import argparse
import os

SIGMA_THRESHOLD = 2.5          # seuil d'ecart-type (papier : 2.5)
MIN_DEVIANT_FEATURES = 5       # nb min de features deviantes (papier : 5)


def load_baseline(path):
    """Charge le profil baseline {feature: {mean, std}}.
    Si absent, retourne None (mode 'tout suspect' pour la 1ere passe)."""
    if path and os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


def read_input(args):
    """Lit les flux soit depuis --csv, soit depuis stdin JSON."""
    if args.csv and os.path.exists(args.csv):
        import csv
        rows = []
        with open(args.csv, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for r in reader:
                # conversion numerique best-effort
                clean = {}
                for k, v in r.items():
                    if k is None:
                        continue
                    kk = k.strip()
                    try:
                        clean[kk] = float(v)
                    except (ValueError, TypeError):
                        clean[kk] = v
                rows.append(clean)
        return rows
    # sinon stdin
    raw = sys.stdin.read().strip()
    if not raw:
        return []
    payload = json.loads(raw)
    if isinstance(payload, dict):
        return payload.get("rows", [])
    if isinstance(payload, list):
        return payload
    return []


def numeric_features(row):
    """Retourne uniquement les paires (feature, valeur numerique)."""
    out = {}
    for k, v in row.items():
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            out[k] = float(v)
    return out


def deviation_analysis(row, baseline, sigma=SIGMA_THRESHOLD):
    """Compte les features qui devient de > SIGMA_THRESHOLD sigma.
    Retourne (nb_deviant, score_total, liste_features)."""
    nums = numeric_features(row)
    deviant = []
    total_score = 0.0
    for feat, val in nums.items():
        ref = baseline.get(feat)
        if not ref:
            continue
        mean = ref.get("mean", 0.0)
        std = ref.get("std", 0.0)
        if std <= 1e-9:
            continue
        z = abs(val - mean) / std
        if z > sigma:
            deviant.append({"feature": feat, "z": round(z, 3)})
            total_score += z
    return len(deviant), round(total_score, 3), deviant


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline", default="baseline.json",
                    help="Chemin du profil baseline JSON")
    ap.add_argument("--csv", default=None,
                    help="Optionnel : lire les flux depuis un CSV")
    ap.add_argument("--sigma", type=float, default=SIGMA_THRESHOLD)
    ap.add_argument("--minfeat", type=int, default=MIN_DEVIANT_FEATURES)
    args = ap.parse_args()

    sigma = args.sigma
    min_feat = args.minfeat

    rows = read_input(args)
    baseline = load_baseline(args.baseline)

    suspects = []
    n_total = len(rows)

    for row in rows:
        if baseline is None:
            # Pas de baseline -> on laisse tout passer vers L2 (cold start)
            row["_deviation_score"] = None
            row["_deviant_features"] = []
            row["_reason"] = "no_baseline_coldstart"
            suspects.append(row)
            continue

        n_dev, score, dev_list = deviation_analysis(row, baseline, sigma)
        if n_dev >= min_feat:
            row["_deviation_score"] = score
            row["_deviant_features"] = dev_list
            row["_reason"] = f"{n_dev}_features_over_{sigma}sigma"
            suspects.append(row)

    result = {
        "agent": "Sentinelle",
        "layer": 1,
        "suspects": suspects,
        "stats": {
            "total_flows": n_total,
            "suspect_flows": len(suspects),
            "suspect_ratio": round(len(suspects) / n_total, 4) if n_total else 0,
            "sigma_threshold": sigma,
            "min_deviant_features": min_feat,
            "baseline_loaded": baseline is not None,
        },
    }
    sys.stdout.write(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
