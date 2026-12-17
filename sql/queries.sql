-- =====================================================================
-- Perceived insecurity vs. recorded crime — example SQL
-- Inseguridad percibida vs. delitos registrados — SQL de ejemplo
--
-- ALL DATA ARE SIMULATED / TODOS LOS DATOS SON SIMULADOS.
-- The CSVs in ../data/ can be loaded into any SQL engine (SQLite,
-- DuckDB, PostgreSQL...) using the schema below. Table and column names
-- match the CSV headers exactly.
-- =====================================================================

-- ---------------------------------------------------------------------
-- Schema
-- ---------------------------------------------------------------------
CREATE TABLE recorded_crime_by_district_month (
    district               TEXT,
    month                  TEXT,    -- 'YYYY-MM'
    population             INTEGER,
    recorded_crimes        INTEGER,
    recorded_rate_per_10k  REAL,    -- recorded crimes per 10,000 residents
    data_origin            TEXT     -- always 'simulated' in this project
);

CREATE TABLE perception_survey (
    respondent_id                    INTEGER,
    district                         TEXT,
    survey_month                     TEXT,    -- 'YYYY-MM'
    age                              INTEGER,
    gender                           TEXT,
    years_in_district                REAL,
    media_hours_per_day              REAL,
    victimised_last_12m              INTEGER, -- 0/1
    knows_victim                     INTEGER, -- 0/1
    trust_institutions_0_10          REAL,
    disorder_cues_seen_0_1           REAL,
    district_recorded_rate_per_10k   REAL,
    perceived_insecurity_0_100       REAL,
    perceived_insecurity_likert_1_5  INTEGER, -- 1 = very safe, 5 = very unsafe
    data_origin                      TEXT     -- always 'simulated'
);

-- ---------------------------------------------------------------------
-- 1. Recorded crime trend by year: is recorded crime rising or falling?
-- ---------------------------------------------------------------------
SELECT
    SUBSTR(month, 1, 4)                    AS year,
    ROUND(AVG(recorded_rate_per_10k), 2)   AS mean_rate_per_10k,
    SUM(recorded_crimes)                   AS total_recorded_crimes
FROM recorded_crime_by_district_month
GROUP BY year
ORDER BY year;

-- ---------------------------------------------------------------------
-- 2. District ranking by recorded rate (whole period)
-- ---------------------------------------------------------------------
SELECT
    district,
    ROUND(AVG(recorded_rate_per_10k), 2)   AS mean_rate_per_10k,
    SUM(recorded_crimes)                   AS total_recorded_crimes
FROM recorded_crime_by_district_month
GROUP BY district
ORDER BY mean_rate_per_10k DESC;

-- ---------------------------------------------------------------------
-- 3. The perception gap: recorded rate vs. how unsafe people feel.
--    A district can rank high on one list and low on the other.
-- ---------------------------------------------------------------------
WITH recorded AS (
    SELECT district,
           AVG(recorded_rate_per_10k) AS mean_recorded_rate
    FROM recorded_crime_by_district_month
    GROUP BY district
),
perceived AS (
    SELECT district,
           COUNT(*)                                            AS respondents,
           AVG(perceived_insecurity_0_100)                     AS mean_perceived,
           AVG(CASE WHEN perceived_insecurity_likert_1_5 >= 4
                    THEN 1.0 ELSE 0.0 END) * 100              AS pct_feels_unsafe,
           AVG(victimised_last_12m) * 100                      AS pct_victimised,
           AVG(media_hours_per_day)                            AS mean_media_hours
    FROM perception_survey
    GROUP BY district
)
SELECT
    r.district,
    ROUND(r.mean_recorded_rate, 2)  AS recorded_rate_per_10k,
    ROUND(p.mean_perceived, 1)      AS perceived_insecurity_0_100,
    ROUND(p.pct_feels_unsafe, 1)    AS pct_feels_unsafe,
    ROUND(p.pct_victimised, 1)      AS pct_victimised,
    ROUND(p.mean_media_hours, 2)    AS mean_media_hours,
    p.respondents
FROM recorded r
JOIN perceived p ON p.district = r.district
ORDER BY perceived_insecurity_0_100 DESC;

-- ---------------------------------------------------------------------
-- 4. Who feels unsafe? Perception by victimisation and media exposure.
--    (The sociological point: direct experience and media diet separate
--    people far more than the district they live in.)
-- ---------------------------------------------------------------------
SELECT
    victimised_last_12m,
    CASE
        WHEN media_hours_per_day < 1.5 THEN 'low (<1.5 h/day)'
        WHEN media_hours_per_day < 3.5 THEN 'medium (1.5-3.5 h/day)'
        ELSE 'high (>3.5 h/day)'
    END                                       AS media_band,
    COUNT(*)                                  AS respondents,
    ROUND(AVG(perceived_insecurity_0_100), 1) AS mean_perceived
FROM perception_survey
GROUP BY victimised_last_12m, media_band
ORDER BY victimised_last_12m, mean_perceived;

-- ---------------------------------------------------------------------
-- 5. Gender and age gradients in perceived insecurity
-- ---------------------------------------------------------------------
SELECT
    gender,
    CASE
        WHEN age < 30 THEN '18-29'
        WHEN age < 45 THEN '30-44'
        WHEN age < 60 THEN '45-59'
        ELSE '60+'
    END                                       AS age_band,
    COUNT(*)                                  AS respondents,
    ROUND(AVG(perceived_insecurity_0_100), 1) AS mean_perceived,
    ROUND(AVG(victimised_last_12m) * 100, 1)  AS pct_victimised
FROM perception_survey
GROUP BY gender, age_band
ORDER BY gender, age_band;

-- ---------------------------------------------------------------------
-- 6. Monthly recorded series for one district (swap the district name)
-- ---------------------------------------------------------------------
SELECT month, recorded_crimes, recorded_rate_per_10k
FROM recorded_crime_by_district_month
WHERE district = 'Kiosco'
ORDER BY month;
