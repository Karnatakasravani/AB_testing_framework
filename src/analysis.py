import os
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

from scipy.stats import chisquare, chi2_contingency, ttest_ind
from statsmodels.stats.power import NormalIndPower


# ---------- Helpers ----------
def load_data(path):
    return pd.read_csv(path)


def preprocess_data(df):
    df = df.rename(columns={
        "userid": "user_id",
        "version": "group",
        "retention_1": "converted",
        "sum_gamerounds": "revenue"
    })
    return df[["user_id", "group", "converted", "revenue"]]


def load_config(path):
    with open(path, 'r') as f:
        return json.load(f)


def save_json(obj, path):
    with open(path, "w") as f:
        json.dump(obj, f, indent=4)


# ---------- 1) Sample Size ----------
def calculate_sample_size(config, output_dir):
    alpha = config["alpha"]
    power = config["power"]
    baseline = config["metrics"]["categorical"]["baseline_conversion_rate"]
    mde = config["metrics"]["categorical"]["minimum_detectable_effect"]

    effect_size = mde / np.sqrt(baseline * (1 - baseline))

    analysis = NormalIndPower()
    sample_size = int(analysis.solve_power(
        effect_size=effect_size,
        power=power,
        alpha=alpha,
        ratio=1
    ))

    result = {
        "metric_name": "converted",
        "alpha": alpha,
        "power": power,
        "baseline_conversion_rate": baseline,
        "minimum_detectable_effect": mde,
        "required_sample_size_per_group": sample_size
    }

    save_json(result, os.path.join(output_dir, "sample_size.json"))


# ---------- 2) SRM Check ----------
def check_srm(df, config, output_dir):
    alpha = config["alpha"]

    counts = df["group"].value_counts()
    control = counts.get("gate_30", 0)
    treatment = counts.get("gate_40", 0)
    total = control + treatment

    chi2, p = chisquare([control, treatment],
                        f_exp=[total * 0.5, total * 0.5])

    result = {
        "control_count": int(control),
        "treatment_count": int(treatment),
        "total_count": int(total),
        "expected_ratio": 0.5,
        "chi2_statistic": float(chi2),
        "p_value": float(p),
        "is_srm_detected": bool(p < alpha)
    }

    save_json(result, os.path.join(output_dir, "srm_check.json"))


# ---------- 3) Chi-square for Conversions ----------
def chi_square_test(df, config, output_dir):
    alpha = config["alpha"]

    contingency = pd.crosstab(df["group"], df["converted"])
    chi2, p, _, _ = chi2_contingency(contingency)

    control_conv = contingency.loc["gate_30", True]
    control_total = contingency.loc["gate_30"].sum()
    treat_conv = contingency.loc["gate_40", True]
    treat_total = contingency.loc["gate_40"].sum()

    result = {
        "metric_name": "converted",
        "control_conversions": int(control_conv),
        "control_total": int(control_total),
        "treatment_conversions": int(treat_conv),
        "treatment_total": int(treat_total),
        "control_conversion_rate": control_conv / control_total,
        "treatment_conversion_rate": treat_conv / treat_total,
        "p_value": float(p),
        "chi2_statistic": float(chi2),
        "is_significant": bool(p < alpha)
    }

    save_json(result, os.path.join(output_dir, "chi_square_results.json"))
    return result


# ---------- 4) T-test for Revenue ----------
def t_test_revenue(df, config, output_dir):
    alpha = config["alpha"]

    converted_df = df[df["converted"] == True]

    control = converted_df[converted_df["group"] == "gate_30"]["revenue"]
    treatment = converted_df[converted_df["group"] == "gate_40"]["revenue"]

    t_stat, p = ttest_ind(control, treatment, equal_var=False)

    # Cohen's d
    pooled_std = np.sqrt((control.var() + treatment.var()) / 2)
    cohens_d = (treatment.mean() - control.mean()) / pooled_std

    result = {
        "metric_name": "revenue",
        "control_mean_revenue": float(control.mean()),
        "treatment_mean_revenue": float(treatment.mean()),
        "t_statistic": float(t_stat),
        "p_value": float(p),
        "confidence_interval_low": float(treatment.mean() - 1.96 * treatment.std()/np.sqrt(len(treatment))),
        "confidence_interval_high": float(treatment.mean() + 1.96 * treatment.std()/np.sqrt(len(treatment))),
        "cohens_d": float(cohens_d),
        "is_significant": bool(p < alpha)
    }

    save_json(result, os.path.join(output_dir, "t_test_results.json"))
    return result


# ---------- 5) Plot Conversion Rates ----------
def plot_conversion(df, output_dir):
    rates = df.groupby("group")["converted"].mean()

    plt.figure()
    rates.plot(kind='bar')
    plt.title("Conversion Rate Comparison")
    plt.ylabel("Conversion Rate")
    plt.xlabel("Group")
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "plots/conversion_rate_comparison.png"))
    plt.close()


# ---------- 6) Plot Revenue Distribution ----------
def plot_revenue(df, output_dir):
    converted_df = df[df["converted"] == True]

    plt.figure()
    sns.boxplot(x="group", y="revenue", data=converted_df)
    plt.title("Revenue Distribution for Converted Users")
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "plots/revenue_distribution.png"))
    plt.close()


# ---------- 7) Summary Report ----------
def generate_summary(chi_res, t_res, srm_path, output_dir):
    with open(srm_path, "r") as f:
        srm = json.load(f)

    effect = chi_res["treatment_conversion_rate"] - chi_res["control_conversion_rate"]

    if chi_res["is_significant"] and effect > 0:
        recommendation = "ship"
    elif not chi_res["is_significant"]:
        recommendation = "iterate"
    else:
        recommendation = "abandon"

    summary = {
        "experiment_summary": {
            "categorical_metric": {
                "metric_name": "converted",
                "is_significant": chi_res["is_significant"],
                "p_value": chi_res["p_value"],
                "observed_effect": effect
            },
            "continuous_metric": {
                "metric_name": "revenue",
                "is_significant": t_res["is_significant"],
                "p_value": t_res["p_value"],
                "observed_effect": t_res["treatment_mean_revenue"] - t_res["control_mean_revenue"]
            }
        },
        "srm_check_passed": not srm["is_srm_detected"],
        "recommendation": recommendation,
        "justification": "Decision based on statistical significance of conversion and revenue metrics."
    }

    save_json(summary, os.path.join(output_dir, "summary_report.json"))


# ---------- MAIN ----------
def main():
    input_path = os.getenv("INPUT_DATA_PATH")
    config_path = os.getenv("CONFIG_PATH")
    output_dir = os.getenv("OUTPUT_DIR")

    os.makedirs(os.path.join(output_dir, "plots"), exist_ok=True)

    df = preprocess_data(load_data(input_path))
    config = load_config(config_path)

    calculate_sample_size(config, output_dir)
    check_srm(df, config, output_dir)
    chi_res = chi_square_test(df, config, output_dir)
    t_res = t_test_revenue(df, config, output_dir)
    plot_conversion(df, output_dir)
    plot_revenue(df, output_dir)
    generate_summary(chi_res, t_res,
                     os.path.join(output_dir, "srm_check.json"),
                     output_dir)


if __name__ == "__main__":
    main()
