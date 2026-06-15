#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AgBC-IDS  |  Utilitaire : generation du profil baseline
=======================================================
Calcule mean/std de chaque feature numerique a partir d'un CSV de trafic
LEGITIME (BENIGN) CICIDS-2017/2018. Ce profil sert a Agent Sentinelle (L1)
pour le filtrage par deviation statistique.

Usage :
    python make_baseline.py --csv benign_traffic.csv --out ../data/baseline.json
    # filtrer sur la colonne Label si presente :
    python make_baseline.py --csv full.csv --label-col Label --benign BENIGN
"""
import csv
import json
import argparse
import math


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", required=True)
    ap.add_argument("--out", default="baseline.json")
    ap.add_argument("--label-col", default=None,
                    help="Nom de la colonne label (ex: Label)")
    ap.add_argument("--benign", default="BENIGN",
                    help="Valeur consideree legitime")
    args = ap.parse_args()

    sums, sqsums, counts = {}, {}, {}

    with open(args.csv, "r", encoding="utf-8", errors="ignore") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if args.label_col and args.label_col in row:
                if str(row[args.label_col]).strip().upper() != args.benign.upper():
                    continue
            for k, v in row.items():
                if k is None or k == args.label_col:
                    continue
                kk = k.strip()
                try:
                    x = float(v)
                except (ValueError, TypeError):
                    continue
                if math.isnan(x) or math.isinf(x):
                    continue
                sums[kk] = sums.get(kk, 0.0) + x
                sqsums[kk] = sqsums.get(kk, 0.0) + x * x
                counts[kk] = counts.get(kk, 0) + 1

    baseline = {}
    for k in sums:
        n = counts[k]
        if n < 2:
            continue
        mean = sums[k] / n
        var = max(0.0, sqsums[k] / n - mean * mean)
        std = math.sqrt(var)
        baseline[k] = {"mean": round(mean, 6), "std": round(std, 6)}

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(baseline, f, ensure_ascii=False, indent=2)

    print(f"Baseline ecrite : {args.out}  ({len(baseline)} features)")


if __name__ == "__main__":
    main()
