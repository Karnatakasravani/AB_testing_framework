# Reusable A/B Testing Analysis Framework (Dockerized)

## 📌 Project Objective

This project implements a reusable, end-to-end A/B testing framework that automates:

- Power analysis (sample size calculation)
- Sample Ratio Mismatch (SRM) validation
- Chi-Square test for categorical metric
- T-test for continuous metric
- Automated visualizations
- Final decision report (ship / iterate / abandon)

The entire pipeline runs with one Docker command and produces standardized outputs.

---

## 🗂 Project Structure

ab-testing-framework/
│
├── config/
│   └── experiment_config.json
├── data/
│   └── cookie_cats.csv
├── output/
│   └── plots/
├── src/
│   └── analysis.py
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── requirements.txt
└── README.md

---

## ⚙ Environment Variables

Documented in `.env.example`:

INPUT_DATA_PATH=data/cookie_cats.csv  
CONFIG_PATH=config/experiment_config.json  
OUTPUT_DIR=output/

---

## 🧪 Input Dataset

The project uses the Cookie Cats A/B testing dataset.

Original columns:

userid | version | sum_gamerounds | retention_1 | retention_7

Mapped internally to framework format:

user_id | group | converted | revenue  
userid | version | retention_1 | sum_gamerounds

---

## ▶ How to Run (One Command)

docker-compose run --rm analysis

This command:
- Builds the Docker image
- Loads the dataset
- Runs full analysis
- Generates all outputs inside `output/`

---

## 📊 Statistical Methods Used

| Step | Method | Purpose |
|-----|--------|---------|
| Power Analysis | NormalIndPower | Required sample size |
| SRM Check | Chi-Square Goodness of Fit | Traffic validation |
| Conversion Test | Chi-Square Test | Compare conversion rates |
| Revenue Test | Independent T-Test | Compare means |
| Effect Size | Cohen’s d | Practical significance |

---

## 📁 Output Files Generated

After successful run:

output/
├── sample_size.json
├── srm_check.json
├── chi_square_results.json
├── t_test_results.json
├── summary_report.json
└── plots/
    ├── conversion_rate_comparison.png
    └── revenue_distribution.png

---

## 🧠 Final Decision Logic

| Condition | Recommendation |
|----------|----------------|
| Significant positive conversion impact | ship |
| Not significant | iterate |
| Negative impact | abandon |

---

## 🐳 Dockerized & Reproducible

The analysis runs entirely inside Docker.  
No manual setup is required.  
Anyone can clone and run with a single command.

---

## ✅ Requirements Satisfied

- Docker + docker-compose execution
- Environment variable configuration
- JSON-based experiment config
- Modular Python analysis pipeline
- Statistical rigor with visualizations
- Reproducible outputs
