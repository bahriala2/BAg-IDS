#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AgBC-IDS  |  Layer 4 -- Agent Executeur
=======================================
Reponse graduee a partir des Certified Decision Events (papier, taxonomie) :

  Tier 1 - Rate Limiting   (severite faible)   : limitation de debit (Firewall API)
  Tier 2 - Block IP        (severite moyenne)  : blocage de l'IP source (Firewall API)
  Tier 3 - VLAN Isolation  (severite haute)    : isolation segment (Switch SSH/Paramiko)
  Tier 4 - Human Escalation(severite critique) : remediation max + escalade SOC
                                                  (human-in-the-loop OBLIGATOIRE)

La severite est derivee de (classe d'attaque x confiance consensus).
En mode --dry-run, AUCUNE action reseau reelle n'est executee : le script
retourne seulement le PLAN d'action (parfait pour la demo et pour laisser n8n
gerer l'approbation Tier 4 via un noeud Wait avant toute action irreversible).

Entree  stdin : sortie de L3  { "certified": [...] }
Sortie stdout : { "actions": [ {tier, action, target, requires_approval} ] }
"""

import sys
import json
import argparse

# Mapping classe d'attaque -> severite de base (0..3)
SEVERITY_MAP = {
    "BENIGN": 0,
    "PortScan": 1,
    "WebAttack": 1,
    "BruteForce": 2,
    "Botnet": 2,
    "DoS": 2,
    "DDoS": 3,
    "Infiltration": 3,
}

TIER_DEF = {
    1: {"name": "Rate Limiting", "tool": "Firewall API (requests)",
        "requires_approval": False},
    2: {"name": "Block IP", "tool": "Firewall API (requests)",
        "requires_approval": False},
    3: {"name": "VLAN Isolation", "tool": "Switch SSH (paramiko)",
        "requires_approval": False},
    4: {"name": "Human-in-the-Loop Escalation",
        "tool": "Slack + PagerDuty + max remediation",
        "requires_approval": True},
}


def read_certified():
    raw = sys.stdin.read().strip()
    if not raw:
        return []
    payload = json.loads(raw)
    if isinstance(payload, dict):
        return payload.get("certified", [])
    if isinstance(payload, list):
        return payload
    return []


def decide_tier(decision_class, confidence):
    """Combine severite de classe et confiance -> tier 1..4."""
    base = SEVERITY_MAP.get(decision_class, 1)
    # escalade si tres haute confiance
    if confidence >= 0.90 and base >= 2:
        base = min(3, base + 1)
    tier = max(1, base + 1)  # base 0->tier1 ... base3->tier4
    return min(4, tier)


def build_action(cert, dry_run):
    cls = cert.get("decision", "BENIGN")
    conf = cert.get("confidence", 0.0)
    src = cert.get("src_ip", "unknown")
    tier = decide_tier(cls, conf)
    tdef = TIER_DEF[tier]

    action = {
        "tier": tier,
        "tier_name": tdef["name"],
        "tool": tdef["tool"],
        "attack_class": cls,
        "confidence": conf,
        "target_ip": src,
        "requires_approval": tdef["requires_approval"],
        "evidence_hash": cert.get("evidence_hash"),
        "block_hash": cert.get("block_hash"),
        "executed": False,
        "dry_run": dry_run,
    }

    # En dry-run on ne fait que planifier. Sinon on appellerait ici les vrais
    # outils (Firewall API / paramiko / Slack). On laisse des stubs surs.
    if not dry_run and not tdef["requires_approval"]:
        action["executed"] = _execute_real(tier, src)
    return action


def _execute_real(tier, target_ip):
    """STUBS surs. A brancher sur ta vraie infra. Retourne True si simule OK."""
    try:
        if tier == 1:
            # requests.post(FIREWALL_API, json={"action":"ratelimit","ip":target_ip})
            sys.stderr.write(f"[exec] rate-limit {target_ip}\n")
        elif tier == 2:
            # requests.post(FIREWALL_API, json={"action":"block","ip":target_ip})
            sys.stderr.write(f"[exec] block {target_ip}\n")
        elif tier == 3:
            # paramiko SSH -> switch -> isolate VLAN
            sys.stderr.write(f"[exec] vlan-isolate {target_ip}\n")
        return True
    except Exception as e:
        sys.stderr.write(f"[error] exec tier {tier}: {e}\n")
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", default=False)
    ap.add_argument("--auto-execute", action="store_true",
                    help="Execute reellement les tiers 1-3 (tier4 reste manuel)")
    args = ap.parse_args()

    dry = not args.auto_execute  # par defaut : dry-run (sur pour la demo)

    certified = read_certified()
    actions = [build_action(c, dry) for c in certified]

    # priorisation : tier le plus haut d'abord
    actions.sort(key=lambda a: a["tier"], reverse=True)

    result = {
        "agent": "Executeur",
        "layer": 4,
        "mode": "dry_run" if dry else "auto_execute",
        "actions": actions,
        "n_actions": len(actions),
        "n_critical_pending": sum(1 for a in actions if a["requires_approval"]),
    }
    sys.stdout.write(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
