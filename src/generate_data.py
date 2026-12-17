"""Generate 100% simulated data: perceived insecurity vs. recorded crime.

IMPORTANT / IMPORTANTE
----------------------
Every record produced by this script is synthetic. The city, districts,
respondents and crime counts are invented for methodological demonstration.
Nothing here describes a real place or real people.

Todos los registros generados son sintéticos. La ciudad, los distritos,
las personas encuestadas y los delitos son inventados con fines
metodológicos. Nada de esto describe un lugar ni personas reales.

Design (the sociological hypothesis baked into the simulation):
perceived insecurity responds only weakly to the recorded crime rate of
one's district, and much more strongly to media consumption, personal
victimisation, visible disorder cues, age and (low) trust in institutions.
The analysis script then *recovers* that structure from the data, which is
the point of the exercise: showing how the gap can be measured.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

SEED = 20261217
ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"

# Fictional districts of a fictional city. Names are invented on purpose so
# nobody mistakes this for a real neighbourhood ranking.
DISTRICTS = [
    # name, population, baseline recorded-crime rate per 10k / month,
    # visible-disorder index 0-1, mean media-consumption shift (hours/day)
    # Disorder and media shifts are deliberately NOT monotone in the
    # recorded rate: that decoupling is what creates a perception gap
    # (e.g. Estero records little crime but looks neglected and watches
    # a lot of crime news; Cumbre records more but feels calmer).
    ("Alba",       48200, 21.0, 0.55,  0.5),
    ("Brisa",      36500, 17.5, 0.20, -0.4),
    ("Cumbre",     52900, 26.0, 0.35, -0.2),
    ("Delta",      41800, 31.5, 0.45,  0.0),
    ("Estero",     29700, 14.0, 0.50,  0.4),
    ("Faro",       61400, 24.5, 0.30, -0.3),
    ("Gavia",      33900, 19.0, 0.65,  0.6),
    ("Horizonte",  55600, 29.0, 0.40, -0.1),
    ("Isla",       27400, 12.5, 0.15, -0.5),
    ("Jardín",     44300, 16.0, 0.25, -0.2),
    ("Kiosco",     38900, 34.0, 0.50,  0.1),
    ("Ladera",     50100, 22.5, 0.60,  0.3),
]

MONTHS = pd.period_range("2023-01", "2025-12", freq="M")
N_RESPONDENTS = 6000


def generate_recorded_crime(rng: np.random.Generator) -> pd.DataFrame:
    """Monthly recorded-crime counts per district (simulated)."""
    rows = []
    for name, population, base_rate, _disorder, _media in DISTRICTS:
        for i, month in enumerate(MONTHS):
            # Slow downward trend (-0.4%/month) + summer seasonality.
            trend = (1 - 0.004) ** i
            seasonal = 1 + 0.12 * np.sin(2 * np.pi * (month.month - 4) / 12)
            expected_rate = base_rate * trend * seasonal
            expected_count = expected_rate * population / 10_000
            count = rng.poisson(expected_count)
            rows.append(
                {
                    "district": name,
                    "month": str(month),
                    "population": population,
                    "recorded_crimes": int(count),
                    "recorded_rate_per_10k": round(count / population * 10_000, 2),
                    "data_origin": "simulated",
                }
            )
    return pd.DataFrame(rows)


def generate_survey(rng: np.random.Generator, crime: pd.DataFrame) -> pd.DataFrame:
    """Individual survey responses on perceived insecurity (simulated)."""
    names = [d[0] for d in DISTRICTS]
    populations = np.array([d[1] for d in DISTRICTS], dtype=float)
    disorder = {d[0]: d[3] for d in DISTRICTS}
    media_shift = {d[0]: d[4] for d in DISTRICTS}

    # Mean recorded rate per district over the whole period (context).
    mean_rate = crime.groupby("district")["recorded_rate_per_10k"].mean().to_dict()

    district = rng.choice(names, size=N_RESPONDENTS, p=populations / populations.sum())
    # Respondents are interviewed across the last 12 simulated months.
    survey_months = MONTHS[-12:]
    month = rng.choice([str(m) for m in survey_months], size=N_RESPONDENTS)

    age = np.clip(rng.normal(46, 17, N_RESPONDENTS), 18, 92).round().astype(int)
    gender = rng.choice(["female", "male", "non_binary"], N_RESPONDENTS, p=[0.51, 0.47, 0.02])
    years_in_district = np.clip(rng.gamma(2.2, 6.0, N_RESPONDENTS), 0, 60).round(1)

    media_hours = np.clip(
        rng.normal(2.6, 1.4, N_RESPONDENTS)
        + np.array([media_shift[d] for d in district]),
        0, 10,
    ).round(2)
    # Personal victimisation in the last 12 months: more likely where the
    # recorded rate is higher, but far from determined by it.
    p_victim = 0.05 + 0.004 * np.array([mean_rate[d] for d in district])
    victimised = (rng.random(N_RESPONDENTS) < p_victim).astype(int)
    knows_victim = (rng.random(N_RESPONDENTS) < np.clip(p_victim * 2.4, 0, 0.8)).astype(int)
    trust_institutions = np.clip(rng.normal(5.2, 2.1, N_RESPONDENTS), 0, 10).round(1)
    disorder_seen = np.clip(
        rng.normal(np.array([disorder[d] for d in district]), 0.18), 0, 1
    ).round(3)

    # Latent perceived insecurity (0-100). Note the small weight on the
    # district's recorded rate versus media / victimisation / disorder.
    rate_z = (np.array([mean_rate[d] for d in district]) - 22.0) / 7.0
    latent = (
        38
        + 3.0 * rate_z                                   # recorded crime: weak
        + 4.6 * media_hours                              # media exposure: strong
        + 13.0 * victimised                              # direct experience
        + 6.0 * knows_victim                             # vicarious experience
        + 16.0 * disorder_seen                           # visible disorder cues
        + 0.16 * (age - 46)                              # age gradient
        + np.where(gender == "female", 4.5, 0.0)         # gender gap
        - 1.7 * trust_institutions                       # institutional trust
        - 0.10 * years_in_district                       # rootedness
        + rng.normal(0, 9, N_RESPONDENTS)
    )
    perceived_score = np.clip(latent, 0, 100).round(1)
    # 1 = very safe ... 5 = very unsafe, derived from the score.
    perceived_likert = pd.cut(
        perceived_score, bins=[-1, 25, 40, 55, 70, 101], labels=[1, 2, 3, 4, 5]
    ).astype(int)

    return pd.DataFrame(
        {
            "respondent_id": np.arange(1, N_RESPONDENTS + 1),
            "district": district,
            "survey_month": month,
            "age": age,
            "gender": gender,
            "years_in_district": years_in_district,
            "media_hours_per_day": media_hours,
            "victimised_last_12m": victimised,
            "knows_victim": knows_victim,
            "trust_institutions_0_10": trust_institutions,
            "disorder_cues_seen_0_1": disorder_seen,
            "district_recorded_rate_per_10k": [round(mean_rate[d], 2) for d in district],
            "perceived_insecurity_0_100": perceived_score,
            "perceived_insecurity_likert_1_5": perceived_likert,
            "data_origin": "simulated",
        }
    )


def main() -> None:
    rng = np.random.default_rng(SEED)
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    crime = generate_recorded_crime(rng)
    survey = generate_survey(rng, crime)

    crime_path = DATA_DIR / "recorded_crime_by_district_month_simulated.csv"
    survey_path = DATA_DIR / "perception_survey_simulated.csv"
    crime.to_csv(crime_path, index=False)
    survey.to_csv(survey_path, index=False)

    print("SIMULATED DATA ONLY / DATOS 100% SIMULADOS")
    print(f"Wrote {crime_path.relative_to(ROOT)}  ({len(crime)} rows)")
    print(f"Wrote {survey_path.relative_to(ROOT)}  ({len(survey)} rows)")


if __name__ == "__main__":
    main()
