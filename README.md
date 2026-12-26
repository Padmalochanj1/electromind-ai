# ElectroMind AI

**Industrial Electrical Fault Intelligence & Predictive Maintenance — Research Prototype 0.1**

ElectroMind AI is an early research prototype for industrial electrical engineers. It currently provides:
- Three-phase induction motor diagnostic input form.
- Transparent, rule-based fault hypothesis ranking.
- Basic electrical measurement calculations.
- CSV time-series anomaly screening.
- Downloadable diagnostic report.
- Session-only case history.

## Important status disclosure

Version 0.1 does **not** contain a trained machine-learning model and does not claim to be trained on public datasets. Its motor diagnosis is a transparent engineering-heuristic demonstrator. The trend screen is statistical anomaly screening, not remaining-useful-life prediction.

Do not use this software to operate equipment, bypass protection, change protection settings, or replace approved safety procedures.

## Run locally

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

## Deploy from GitHub using Streamlit Community Cloud

1. Create a **public GitHub repository** named `electromind-ai`.
2. Upload/push all files from this repository.
3. Sign in at https://share.streamlit.io/ using GitHub.
4. Select **Create app**.
5. Choose your repository, branch `main`, and main file path `app.py`.
6. Deploy.

Official guide: https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy

## Repository structure

```text
electromind-ai/
├── app.py
├── requirements.txt
├── README.md
├── src/
│   ├── __init__.py
│   └── diagnosis.py
├── data/
│   ├── README.md
│   └── sample_motor_trend.csv
├── tests/
│   └── test_diagnosis.py
└── .streamlit/
    └── config.toml
```

## Public dataset-first research plan

Do not combine datasets blindly. Each source needs a documented adapter and a data card.

Suggested initial benchmarks:
- Case Western Reserve University (CWRU) bearing data: https://engineering.case.edu/bearingdatacenter
- Paderborn University bearing data: https://mb.uni-paderborn.de/kat/forschung/kat-datacenter/bearing-datacenter
- Other public motor fault datasets only after checking source, licence, labels, sensor channels and experimental setup.

### Dataset intake checklist
- Record source URL, owner, licence and citation.
- Preserve original files and labels.
- Record equipment identity, run identity, load, speed and sampling rate.
- Document sensor placement and channel units.
- Split training/test by physical asset or run where possible, not by randomly splitting adjacent signal windows.
- Keep a separate external dataset for cross-dataset evaluation.
- Never describe simulated data as measured data.

## Planned ML data contract

A normalized feature table may contain:

```text
dataset_id
asset_id
run_id
timestamp
operating_condition
voltage_rms
current_rms
temperature
vibration_rms
speed_rpm
load_pct
fault_label
```

Not all public datasets contain all these channels. Missing channels must be handled by dataset-specific model pipelines; do not fill unavailable measurements with invented values.

## Planned roadmap

1. Dataset adapters and data cards.
2. Reproducible feature extraction and train/test splits.
3. Baselines: DummyClassifier, Random Forest and XGBoost (where appropriate).
4. Evaluation: macro-F1, per-class recall, confusion matrix, calibration and cross-dataset testing.
5. Add model inference behind a stable interface.
6. Add verified plant cases only with permission, labels and data governance.
7. Add plant-specific adaptation and drift monitoring.

## Safety

This is a decision-support research prototype. All outputs require qualified engineering verification. Follow site electrical safety rules, isolation/LOTO procedures, OEM limits and applicable standards. The application does not issue control commands.
