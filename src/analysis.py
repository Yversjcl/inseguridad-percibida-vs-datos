"""Analyse the gap between perceived insecurity and recorded crime.

All inputs are SIMULATED (see generate_data.py). Outputs are summary
tables (CSV) and charts (PNG) in outputs/, plus a printed digest of the
key figures quoted in the README.

Method in one line: compare, district by district and month by month,
what people *feel* with what gets *recorded*, then ask which individual
characteristics actually predict the feeling (standardised OLS, fitted
with numpy so the project needs no scikit-learn).
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # headless: write PNGs, never open a window
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
OUT_DIR = ROOT / "outputs"

INK = "#1d2733"
ACCENT = "#e4572e"   # coral, echoing the author's portfolio
TEAL = "#177e89"
GREY = "#8a94a6"


def zscore(series: pd.Series) -> pd.Series:
    return (series - series.mean()) / series.std(ddof=0)


def district_summary(crime: pd.DataFrame, survey: pd.DataFrame) -> pd.DataFrame:
    recorded = (
        crime.groupby("district")
        .agg(
            population=("population", "first"),
            mean_recorded_rate_per_10k=("recorded_rate_per_10k", "mean"),
            total_recorded_crimes=("recorded_crimes", "sum"),
        )
        .reset_index()
    )
    perceived = (
        survey.groupby("district")
        .agg(
            respondents=("respondent_id", "count"),
            mean_perceived_insecurity=("perceived_insecurity_0_100", "mean"),
            pct_feels_unsafe=("perceived_insecurity_likert_1_5", lambda s: (s >= 4).mean() * 100),
            pct_victimised=("victimised_last_12m", lambda s: s.mean() * 100),
            mean_media_hours=("media_hours_per_day", "mean"),
        )
        .reset_index()
    )
    summary = recorded.merge(perceived, on="district", how="inner")
    # The "perception gap": how much more (or less) unsafe a district
    # feels than its recorded rate would predict, in standard deviations.
    summary["perception_gap_z"] = zscore(summary["mean_perceived_insecurity"]) - zscore(
        summary["mean_recorded_rate_per_10k"]
    )
    return summary.sort_values("perception_gap_z", ascending=False).round(2)


def monthly_trends(crime: pd.DataFrame, survey: pd.DataFrame) -> pd.DataFrame:
    recorded = (
        crime.groupby("month")["recorded_rate_per_10k"].mean().rename("mean_recorded_rate_per_10k")
    )
    perceived = (
        survey.groupby("survey_month")["perceived_insecurity_0_100"]
        .mean()
        .rename("mean_perceived_insecurity")
    )
    trends = pd.concat([recorded, perceived], axis=1).reset_index(names="month")
    # Index both series to 100 at their first observed month so the two
    # very different units can share one chart honestly.
    for col in ["mean_recorded_rate_per_10k", "mean_perceived_insecurity"]:
        first = trends[col].dropna().iloc[0]
        trends[col + "_index100"] = trends[col] / first * 100
    return trends.round(2)


def standardised_ols(survey: pd.DataFrame) -> pd.DataFrame:
    """OLS on z-scored variables: coefficients read as 'SD change in
    perceived insecurity per 1 SD change in the predictor'."""
    df = survey.copy()
    df["female"] = (df["gender"] == "female").astype(int)
    predictors = {
        "district_recorded_rate_per_10k": "Recorded crime rate (district)",
        "media_hours_per_day": "Media consumption (h/day)",
        "victimised_last_12m": "Victimised, last 12 months",
        "knows_victim": "Knows a victim",
        "disorder_cues_seen_0_1": "Visible disorder cues",
        "age": "Age",
        "female": "Female",
        "trust_institutions_0_10": "Trust in institutions",
        "years_in_district": "Years living in district",
    }
    y = zscore(df["perceived_insecurity_0_100"]).to_numpy()
    X = np.column_stack([zscore(df[col]).to_numpy() for col in predictors])
    X = np.column_stack([np.ones(len(df)), X])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    fitted = X @ beta
    ss_res = float(((y - fitted) ** 2).sum())
    ss_tot = float(((y - y.mean()) ** 2).sum())
    r_squared = 1 - ss_res / ss_tot

    table = pd.DataFrame(
        {
            "predictor": list(predictors.values()),
            "standardised_coefficient": beta[1:].round(3),
        }
    ).sort_values("standardised_coefficient", key=abs, ascending=False)
    table.attrs["r_squared"] = r_squared
    return table


def chart_scatter(summary: pd.DataFrame) -> Path:
    fig, ax = plt.subplots(figsize=(8, 5.2))
    ax.scatter(
        summary["mean_recorded_rate_per_10k"],
        summary["mean_perceived_insecurity"],
        s=summary["population"] / 350,
        color=TEAL, alpha=0.75, edgecolor="white", linewidth=1.2, zorder=3,
    )
    for _, row in summary.iterrows():
        ax.annotate(row["district"], (row["mean_recorded_rate_per_10k"],
                                       row["mean_perceived_insecurity"]),
                    fontsize=8, color=INK, xytext=(5, 5), textcoords="offset points")
    # Reference line: the average relationship, not a causal claim.
    x = summary["mean_recorded_rate_per_10k"].to_numpy()
    y = summary["mean_perceived_insecurity"].to_numpy()
    slope, intercept = np.polyfit(x, y, 1)
    xs = np.linspace(x.min() - 1, x.max() + 1, 50)
    ax.plot(xs, slope * xs + intercept, color=GREY, linestyle="--", linewidth=1)
    r = np.corrcoef(x, y)[0, 1]
    ax.set_xlabel("Recorded crimes per 10,000 residents / month (simulated)")
    ax.set_ylabel("Mean perceived insecurity, 0–100 (simulated survey)")
    ax.set_title(f"What is recorded vs. what is felt, by district  (r = {r:.2f})",
                 color=INK, fontsize=12, weight="bold", loc="left")
    ax.grid(alpha=0.25)
    fig.tight_layout()
    path = OUT_DIR / "01_recorded_vs_perceived_by_district.png"
    fig.savefig(path, dpi=200)
    plt.close(fig)
    return path


def chart_trends(trends: pd.DataFrame) -> Path:
    fig, ax = plt.subplots(figsize=(8, 5.2))
    months = pd.PeriodIndex(trends["month"], freq="M").to_timestamp()
    ax.plot(months, trends["mean_recorded_rate_per_10k_index100"],
            color=TEAL, linewidth=2.2, label="Recorded crime rate (index = 100)")
    perceived = trends.dropna(subset=["mean_perceived_insecurity_index100"])
    ax.plot(pd.PeriodIndex(perceived["month"], freq="M").to_timestamp(),
            perceived["mean_perceived_insecurity_index100"],
            color=ACCENT, linewidth=2.2, marker="o", markersize=3.5,
            label="Perceived insecurity, survey year (index = 100)")
    ax.axhline(100, color=GREY, linewidth=0.8, linestyle=":")
    ax.set_ylabel("Index (first month = 100)")
    ax.set_title("Recorded crime drifts down; the feeling does not follow",
                 color=INK, fontsize=12, weight="bold", loc="left")
    ax.legend(frameon=False, fontsize=9)
    ax.grid(alpha=0.25)
    fig.autofmt_xdate(rotation=0)
    fig.tight_layout()
    path = OUT_DIR / "02_trends_recorded_vs_perceived.png"
    fig.savefig(path, dpi=200)
    plt.close(fig)
    return path


def chart_coefficients(coefs: pd.DataFrame) -> Path:
    plot = coefs.sort_values("standardised_coefficient")
    colours = [ACCENT if v > 0 else TEAL for v in plot["standardised_coefficient"]]
    fig, ax = plt.subplots(figsize=(8, 5.2))
    ax.barh(plot["predictor"], plot["standardised_coefficient"], color=colours, alpha=0.9)
    ax.axvline(0, color=INK, linewidth=0.9)
    for i, v in enumerate(plot["standardised_coefficient"]):
        ax.text(v + (0.012 if v >= 0 else -0.012), i, f"{v:+.2f}",
                va="center", ha="left" if v >= 0 else "right", fontsize=9, color=INK)
    ax.set_xlim(-0.34, 0.54)
    ax.set_xlabel("Standardised coefficient (SD of perceived insecurity per 1 SD)")
    ax.set_title("What predicts feeling unsafe? (simulated, OLS)",
                 color=INK, fontsize=12, weight="bold", loc="left")
    ax.grid(axis="x", alpha=0.25)
    fig.tight_layout()
    path = OUT_DIR / "03_what_predicts_perceived_insecurity.png"
    fig.savefig(path, dpi=200)
    plt.close(fig)
    return path


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    crime = pd.read_csv(DATA_DIR / "recorded_crime_by_district_month_simulated.csv")
    survey = pd.read_csv(DATA_DIR / "perception_survey_simulated.csv")
    assert (crime["data_origin"] == "simulated").all()
    assert (survey["data_origin"] == "simulated").all()

    summary = district_summary(crime, survey)
    trends = monthly_trends(crime, survey)
    coefs = standardised_ols(survey)

    summary.to_csv(OUT_DIR / "district_summary.csv", index=False)
    trends.to_csv(OUT_DIR / "monthly_trends.csv", index=False)
    coefs.to_csv(OUT_DIR / "ols_standardised_coefficients.csv", index=False)
    charts = [chart_scatter(summary), chart_trends(trends), chart_coefficients(coefs)]

    # ---- Digest of headline figures (quoted in the README) ----
    r_district = summary["mean_recorded_rate_per_10k"].corr(
        summary["mean_perceived_insecurity"])
    r_individual = survey["district_recorded_rate_per_10k"].corr(
        survey["perceived_insecurity_0_100"])
    first_year = crime[crime["month"] <= "2023-12"]["recorded_rate_per_10k"].mean()
    last_year = crime[crime["month"] >= "2025-01"]["recorded_rate_per_10k"].mean()
    print("SIMULATED DATA ONLY / DATOS 100% SIMULADOS")
    print(f"Respondents: {len(survey)} | Districts: {summary.shape[0]} | "
          f"Months of recorded series: {crime['month'].nunique()}")
    print(f"District-level correlation recorded vs perceived: r = {r_district:.2f}")
    print(f"Individual-level correlation recorded rate vs perceived: r = {r_individual:.2f}")
    print(f"Recorded rate, mean 2023 vs 2025: {first_year:.1f} -> {last_year:.1f} "
          f"per 10k/month ({(last_year / first_year - 1) * 100:+.1f}%)")
    print(f"OLS R^2 = {coefs.attrs['r_squared']:.3f}")
    print("\nStandardised coefficients:")
    print(coefs.to_string(index=False))
    print("\nPerception gap by district (z):")
    print(summary[["district", "mean_recorded_rate_per_10k",
                   "mean_perceived_insecurity", "perception_gap_z"]].to_string(index=False))
    print("\nCharts:")
    for chart in charts:
        print(f"  {chart.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
