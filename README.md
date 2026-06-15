<div align="center">

# BAg-IDS

### A Blockchain-Enabled Agentic AI Architecture for Intelligent Intrusion Detection

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/)
[![n8n](https://img.shields.io/badge/orchestration-n8n-EA4B71.svg)](https://n8n.io/)
[![Hyperledger Fabric](https://img.shields.io/badge/blockchain-Hyperledger%20Fabric-2F3134.svg)](https://www.hyperledger.org/projects/fabric)
[![Status](https://img.shields.io/badge/status-research%20prototype-orange.svg)]()

*Four specialized autonomous agents · Calibrated probabilistic ensemble · Blockchain-certified decisions · Graduated remediation*

</div>

---

## Overview

**BAg-IDS** is a four-layer agentic intrusion detection system that unifies autonomous AI agents with a permissioned blockchain trust layer. A collaborative ecosystem of four specialized agents — **Sentinel**, **Data Scientist**, **Notary**, and **Executor** — continuously observes, reasons, plans, and acts across distributed network environments, while a Hyperledger Fabric ledger guarantees the immutability and auditability of every autonomous decision.

The detection core combines three complementary deep models (**RNN, CNN, DNN**) under a **Conscious Weighted Consensus**, formalized as a calibrated probabilistic fusion (linear opinion pool). Decisions are certified on-chain via a `validateVote()` smart contract under Byzantine Fault-Tolerant endorsement before any graduated remediation is triggered.

This repository accompanies the paper *"BAg-IDS: A Blockchain-Enabled Agentic AI Architecture for Intelligent Intrusion Detection"* (Bahri, Jemili & Korbaa, 2026).

## Architecture

```
                          ┌─────────────────────────────────────────────┐
   Network flows  ───────▶│  LAYER 1 · Sentinel Agent                   │
   (CSV / NFStream)       │  PRPA · baseline filtering (|z|>2.5σ, ≥5 ft) │
                          └───────────────────────┬─────────────────────┘
                                                  ▼
                          ┌─────────────────────────────────────────────┐
                          │  LAYER 2 · Data Scientist Agent             │
                          │  RNN + CNN + DNN ensemble                    │
                          │  Conscious Weighted Consensus (Bayesian)     │
                          │  LLM reasoning + SHAP (XAI)                  │
                          └───────────────────────┬─────────────────────┘
                                                  ▼
                          ┌─────────────────────────────────────────────┐
                          │  LAYER 3 · Notary Agent                     │
                          │  Hyperledger Fabric · validateVote() · BFT   │
                          │  → Certified Decision Event (immutable)      │
                          └───────────────────────┬─────────────────────┘
                                                  ▼
                          ┌─────────────────────────────────────────────┐
                          │  LAYER 4 · Executor Agent                   │
                          │  Tier 1 Rate-limit · Tier 2 Block IP         │
                          │  Tier 3 VLAN isolation · Tier 4 Human escal. │
                          └─────────────────────────────────────────────┘
                                   │  feedback → weight recalibration  ▲
                                   └───────────────────────────────────┘
```

## Key Features

- **Four autonomous agents** following a Perception–Reasoning–Planning–Action (PRPA) cycle.
- **Calibrated probabilistic ensemble** — RNN + CNN + DNN fused via a linear opinion pool with temperature calibration and a probabilistic rejection region (τ = 0.70).
- **Explainability** — SHAP feature attribution plus LLM-generated natural-language threat assessments.
- **Blockchain trust layer** — Hyperledger Fabric `validateVote()` chaincode with BFT endorsement (quorum ≥ 2/3, confidence ≥ 0.70, SHA-256 evidence integrity). A local mock ledger is provided for demos.
- **Graduated remediation** — four severity tiers with human-in-the-loop escalation for critical events.
- **n8n orchestration** — an importable workflow wires the whole pipeline together.
- **Live dashboard** — KPIs, attack-class and tier breakdowns, model weights, and a visual blockchain integrity chain.

## Repository Structure

```
BAg-IDS/
├── scripts/            # The four agents + utilities
│   ├── 01_sentinel_filter.py
│   ├── 02_datascientist_ensemble.py
│   ├── 03_notary_blockchain.py
│   ├── 04_executor_response.py
│   └── make_baseline.py
├── data/               # Demo CSV, baseline profile, model weights
├── n8n/                # Importable n8n workflow (JSON)
├── dashboard/          # Self-contained HTML dashboard + generator
├── docs/               # Installation & usage guides
├── paper/              # Manuscript (PDF)
├── requirements.txt
└── LICENSE
```

## Quick Start

### Prerequisites
- Python 3.10+
- (Optional) [n8n](https://n8n.io/) for orchestration
- (Optional) [Ollama](https://ollama.com/) or LM Studio for the LLM reasoning agent
- (Optional) Hyperledger Fabric for the real blockchain layer (a mock is included)

### Installation
```bash
git clone https://github.com/bahriala2/BAg-IDS.git
cd BAg-IDS
pip install -r requirements.txt
```

### Run the pipeline (simulation mode, no trained models required)
```bash
cd scripts
python 01_sentinel_filter.py --baseline ../data/baseline.json --csv ../data/demo_flows.csv \
  | python 02_datascientist_ensemble.py --simulate \
  | python 03_notary_blockchain.py --mode mock --ledger ../logs/ledger.jsonl --threshold 0.4 \
  | python 04_executor_response.py
```

### Use your own trained models
Place `rnn_model.h5`, `cnn_model.h5`, `dnn_model.h5`, and `feature_order.json` in `models/`, then drop the `--simulate` flag.

### n8n orchestration
Import `n8n/workflow.json` into n8n. Before launching n8n, allow the Code nodes to call Python:
```bash
export NODE_FUNCTION_ALLOW_BUILTIN=child_process,fs
export NODE_FUNCTION_ALLOW_EXTERNAL=*
```

### Dashboard
```bash
cd scripts
python make_dashboard.py --logs ../logs --out ../dashboard/dashboard.html
# then open dashboard/dashboard.html in a browser
```

## Results (CICIDS2017)

| Model | Accuracy | Precision | F1 | Type |
|-------|:--------:|:---------:|:--:|:----:|
| Random Forest | 99.86 | 99.86 | — | ML |
| Decision Tree | 99.83 | 99.83 | — | ML |
| RNN | 99.74 | 99.73 | 99.73 | DL |
| CNN | 99.33 | 99.33 | 99.29 | DL |
| KNN | 98.60 | 98.62 | — | ML |
| DNN | 95.86 | 96.05 | 95.43 | DL |
| **BAg-IDS ensemble** | **≈ 99.8\*** | — | — | Ensemble |

\* RNN/CNN/DNN and classical-ML figures are measured on CICIDS2017. The ensemble value is a **projected** estimate pending a dedicated fusion experiment.

## Citation

```bibtex
@article{bahri2026bagids,
  title   = {BAg-IDS: A Blockchain-Enabled Agentic AI Architecture for Intelligent Intrusion Detection},
  author  = {Bahri, Mohamed Ala Eddine and Jemili, Farah and Korbaa, Ouajdi},
  year    = {2026},
  note    = {ISITCom, University of Sousse, Tunisia},
  url     = {https://github.com/bahriala2/BAg-IDS}
}
```

## License

Released under the [MIT License](LICENSE).

## Acknowledgements

Developed at **ISITCom** and the **MARS Research Laboratory (LR17ES05)**, University of Sousse, Tunisia.
