#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AgBC-IDS  |  Layer 3 -- Agent Notaire
=====================================
Validation et certification blockchain via le smart contract validateVote().

Protocole d'endossement Byzantine Fault-Tolerant (papier) :
  1) Endorsement : chaque pair execute validateVote(votes) et verifie
       (i)   quorum minimal de modeles     : >= 2 sur 3
       (ii)  seuil de confiance consensus  : >= 0.70
       (iii) integrite du hash d'evidence  : SHA-256 present et valide
  2) Commit : si les conditions sont remplies -> Certified Decision Event
       inscrit au registre immuable.

MODE :
  --mode mock    : simule l'endossement (demo immediate, AUCUN Fabric requis).
                   Ecrit un registre local append-only logs/ledger.jsonl
                   (chaque bloc chaine le hash du precedent -> immuabilite demo).
  --mode fabric  : appelle un vrai reseau Hyperledger Fabric via une passerelle
                   HTTP (Fabric Gateway REST). URL passee par --fabric-url.

L'INTERFACE EST IDENTIQUE dans les deux modes : tu bascules mock -> fabric
sans changer le workflow n8n, juste le parametre --mode.

Entree  stdin : sortie de L2  { "decisions": [...] }
Sortie stdout : { "certified": [...], "rejected": [...] }
"""

import sys
import json
import argparse
import os
import hashlib
import time

QUORUM_MIN_MODELS = 2          # >= 2 / 3 (papier)
CONFIDENCE_THRESHOLD = 0.70    # >= 0.70 (papier)


def read_decisions():
    raw = sys.stdin.read().strip()
    if not raw:
        return []
    payload = json.loads(raw)
    if isinstance(payload, dict):
        return payload.get("decisions", [])
    if isinstance(payload, list):
        return payload
    return []


def validate_vote(decision, quorum_min, conf_threshold):
    """Reproduit la logique du chaincode validateVote(votes).
    Retourne (is_valid, checks: dict)."""
    n_models = decision.get("n_models_voting", 0)
    confidence = decision.get("confidence", 0.0)
    ev_hash = decision.get("evidence_hash", "")

    checks = {
        "quorum_ok": n_models >= quorum_min,
        "confidence_ok": confidence >= conf_threshold,
        "hash_ok": isinstance(ev_hash, str) and len(ev_hash) == 64,
    }
    is_valid = all(checks.values())
    return is_valid, checks


# --------------------------------------------------------------------------
#  MODE MOCK : registre local chaine (proof-of-concept d'immuabilite)
# --------------------------------------------------------------------------
def last_block_hash(ledger_path):
    if not os.path.exists(ledger_path):
        return "0" * 64
    last = None
    with open(ledger_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                last = line
    if not last:
        return "0" * 64
    try:
        return json.loads(last).get("block_hash", "0" * 64)
    except json.JSONDecodeError:
        return "0" * 64


def commit_mock(decision, checks, ledger_path):
    prev = last_block_hash(ledger_path)
    block = {
        "timestamp": time.time(),
        "iso_time": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "decision": decision.get("decision"),
        "confidence": decision.get("confidence"),
        "evidence_hash": decision.get("evidence_hash"),
        "src_ip": decision.get("src_ip"),
        "dst_ip": decision.get("dst_ip"),
        "votes_weights": decision.get("weights"),
        "checks": checks,
        "prev_hash": prev,
    }
    block_payload = json.dumps(block, sort_keys=True, ensure_ascii=False)
    block["block_hash"] = hashlib.sha256(
        (prev + block_payload).encode("utf-8")).hexdigest()

    os.makedirs(os.path.dirname(ledger_path) or ".", exist_ok=True)
    with open(ledger_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(block, ensure_ascii=False) + "\n")
    return block["block_hash"]


# --------------------------------------------------------------------------
#  MODE FABRIC : passerelle HTTP vers Hyperledger Fabric
# --------------------------------------------------------------------------
def commit_fabric(decision, checks, fabric_url):
    """Appelle la Fabric Gateway REST. A adapter a ta passerelle.
    Attendu : POST {fabric_url}/invoke  body={function, args}"""
    try:
        import urllib.request
        body = json.dumps({
            "channel": "agbcids-channel",
            "chaincode": "agbcids",
            "function": "validateVote",
            "args": [json.dumps({
                "decision": decision.get("decision"),
                "confidence": decision.get("confidence"),
                "evidence_hash": decision.get("evidence_hash"),
                "weights": decision.get("weights"),
            })],
        }).encode("utf-8")
        req = urllib.request.Request(
            f"{fabric_url}/invoke", data=body,
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data.get("txId") or data.get("block_hash") or "fabric_committed"
    except Exception as e:
        sys.stderr.write(f"[error] Fabric commit: {e}\n")
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["mock", "fabric"], default="mock")
    ap.add_argument("--ledger", default="logs/ledger.jsonl")
    ap.add_argument("--fabric-url", default="http://localhost:8801")
    ap.add_argument("--quorum", type=int, default=QUORUM_MIN_MODELS)
    ap.add_argument("--threshold", type=float, default=CONFIDENCE_THRESHOLD)
    args = ap.parse_args()

    quorum_min = args.quorum
    conf_threshold = args.threshold

    decisions = read_decisions()
    certified, rejected = [], []

    for dec in decisions:
        is_valid, checks = validate_vote(dec, quorum_min, conf_threshold)
        if not is_valid:
            rejected.append({**dec, "checks": checks,
                             "reason": "endorsement_failed"})
            continue

        if args.mode == "mock":
            block_hash = commit_mock(dec, checks, args.ledger)
        else:
            block_hash = commit_fabric(dec, checks, args.fabric_url)
            if block_hash is None:
                rejected.append({**dec, "checks": checks,
                                 "reason": "fabric_unavailable"})
                continue

        certified.append({
            **dec,
            "checks": checks,
            "certified": True,
            "block_hash": block_hash,
            "ledger_mode": args.mode,
        })

    result = {
        "agent": "Notaire",
        "layer": 3,
        "mode": args.mode,
        "certified": certified,
        "rejected": rejected,
        "n_certified": len(certified),
        "n_rejected": len(rejected),
    }
    sys.stdout.write(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
