# Inseguridad percibida vs. datos registrados
# Perceived insecurity vs. recorded crime

> **⚠️ Datos 100% simulados / 100% simulated data.**
> La ciudad, los 12 distritos, las 6.000 personas encuestadas y los delitos
> registrados de este proyecto son **inventados** (semilla fija, ver
> `src/generate_data.py`). Ninguna cifra describe un lugar ni personas
> reales. El objetivo es demostrar el método: cómo medir la brecha entre
> lo que se registra y lo que se siente.
>
> The city, its 12 districts, the 6,000 survey respondents and the recorded
> crimes in this project are **invented** (fixed seed, see
> `src/generate_data.py`). No figure describes a real place or real people.
> The point is the method: how to measure the gap between what is recorded
> and what is felt.

---

## 🇪🇸 Español

### La pregunta sociológica

Cuando una ciudad dice «hay más inseguridad que nunca», ¿de qué está
hablando: de los delitos que se registran o del miedo que se siente? La
sociología del delito lleva décadas mostrando que ambas cosas se mueven
con lógicas distintas. Este proyecto construye un laboratorio con datos
simulados para medir esa brecha con herramientas de data analytics:

- ¿Cuánto se parece el ranking de distritos por delito registrado al
  ranking por inseguridad percibida?
- Si el delito registrado baja, ¿baja también el miedo?
- ¿Qué predice mejor sentirse inseguro: vivir en un distrito con más
  delito registrado, haber sido víctima, consumir mucha información
  sobre crimen, ver desorden en la calle o desconfiar de las instituciones?

### Método

1. **Generación simulada con hipótesis explícita** (`src/generate_data.py`,
   semilla `20261217`): serie mensual de delitos registrados en 12 distritos
   ficticios (2023–2025, 432 filas) y encuesta de percepción a 6.000 personas
   ficticias (2025). La hipótesis incorporada en la simulación es que la
   percepción responde débilmente a la tasa registrada del distrito y con
   más fuerza a medios, victimización, desorden visible, edad, género y
   confianza institucional. El análisis debe *recuperar* esa estructura.
2. **Comparación por distrito**: tasa registrada media vs. inseguridad
   percibida media, correlación y «brecha de percepción» en desviaciones
   estándar (z de percepción − z de registro).
3. **Comparación en el tiempo**: series indexadas a 100 para poner en un
   mismo gráfico unidades incomparables sin engañar.
4. **Modelo explicativo**: OLS con variables estandarizadas (coeficientes
   comparables entre sí), ajustado con `numpy` — sin necesidad de
   scikit-learn.
5. **SQL de ejemplo** (`sql/queries.sql`) con el esquema y las consultas
   equivalentes: tendencia anual, ranking de distritos, brecha de
   percepción y gradientes por victimización, medios, género y edad.

### Hallazgos (del análisis simulado)

- **La brecha existe y es medible.** A nivel de distrito, registro y
  percepción correlacionan **r = 0,72**: se parecen, pero no son lo mismo.
  A nivel individual, la tasa registrada del distrito solo correlaciona
  **r = 0,25** con lo insegura que se siente una persona.
- **Distritos que se sienten peor de lo que registran**: Gavia (brecha
  **+1,40 z**; registra 17,6 delitos/10k/mes y se siente en 57,3/100) y
  Estero (**+1,14 z**; registra solo 12,8 y se siente en 51,5). En el otro
  extremo, Faro se siente mejor de lo que registra (**−0,85 z**).
- **El registro baja; el miedo, no.** La tasa registrada media cae de
  **21,9 a 19,8** delitos por 10.000 habitantes/mes entre 2023 y 2025
  (**−9,6%**), mientras la inseguridad percibida se mantiene plana
  (52,0 → 53,5 en el año de encuesta). En la ciudad simulada, el 43,0% se
  siente inseguro (Likert ≥ 4) pese a la mejora registrada.
- **Lo que predice sentirse inseguro no es, sobre todo, el delito
  registrado.** Coeficientes estandarizados (OLS, R² = 0,61):
  consumo de medios **+0,45**, victimización en 12 meses **+0,30**,
  desorden visible **+0,25**, confianza institucional **−0,25**, conocer
  a una víctima **+0,20**, edad **+0,19**, **tasa registrada del distrito
  +0,17**, ser mujer **+0,15**, años en el distrito **−0,06**.
- En medias simples: quien fue víctima se siente en **63,5/100** frente a
  **50,9** de quien no; quien consume >3,5 h/día de medios, **61,4** frente
  a **43,3** de quien consume <1,5 h. Las mujeres puntúan **54,8** frente a
  **50,4** de los hombres, con victimización similar: la brecha de género
  en el miedo no se explica por la victimización medida.

![Registro vs. percepción por distrito](outputs/01_recorded_vs_perceived_by_district.png)

![Tendencias: registro vs. percepción](outputs/02_trends_recorded_vs_perceived.png)

![Qué predice sentirse inseguro](outputs/03_what_predicts_perceived_insecurity.png)

### Limitaciones y sesgos (también en el mundo real)

- **Datos simulados**: los hallazgos describen la hipótesis con la que se
  generaron los datos, no ninguna ciudad. Su valor es metodológico.
- **Denuncia ≠ victimización ≠ delito ocurrido.** El registro depende de
  que la víctima denuncie y de cómo clasifique la institución; hay una
  «cifra oscura» que ninguna serie administrativa ve. Por eso las
  encuestas de victimización existen.
- **Muestra de encuesta**: en un estudio real habría que discutir marco
  muestral, no respuesta (¿responden más quienes tienen miedo, o menos?),
  modo de entrevista y ponderación. Aquí la muestra es sintética y
  proporcional a la población de cada distrito.
- **Medios y causalidad**: que el consumo de medios prediga el miedo no
  prueba que lo cause; quien ya tiene miedo puede buscar más noticias de
  crimen. El OLS describe asociación, no causalidad.
- **Falacia ecológica**: la correlación por distrito (0,72) es mucho mayor
  que la individual (0,25). Agregar infla la relación; concluir sobre
  personas desde medias de distrito sería un error clásico.
- **Qué cuenta como «desorden»** es una construcción social: las señales
  visibles (grafitis, locales cerrados, grupos en la calle) se leen con
  códigos de clase, edad y etnia. Medirlas sin discutirlo reproduce el
  sesgo que se pretende estudiar.

### Cómo ejecutarlo

```bash
pip install -r requirements.txt
python src/generate_data.py   # regenera los CSV simulados (semilla fija)
python src/analysis.py        # tablas y gráficos en outputs/
```

Los CSV simulados y los gráficos ya vienen en el repo, así que también
puedes explorar los resultados sin ejecutar nada.

---

## 🇬🇧 English

### The sociological question

When a city says "insecurity is worse than ever", what is it talking
about: the crimes that get recorded, or the fear that gets felt?
Criminology and sociology have shown for decades that the two move to
different logics. This project builds a simulated-data lab to measure
that gap with data-analytics tools:

- How similar is the district ranking by recorded crime to the ranking
  by perceived insecurity?
- If recorded crime falls, does fear fall with it?
- What best predicts feeling unsafe: living in a higher-crime district,
  having been victimised, heavy crime-media consumption, visible street
  disorder, or low institutional trust?

### Method

1. **Simulation with an explicit hypothesis** (`src/generate_data.py`,
   seed `20261217`): a monthly recorded-crime series for 12 fictional
   districts (2023–2025, 432 rows) and a perception survey of 6,000
   fictional respondents (2025). The hypothesis baked into the simulation
   is that perception responds weakly to the district's recorded rate and
   more strongly to media, victimisation, visible disorder, age, gender
   and institutional trust. The analysis then has to *recover* that
   structure from the data.
2. **District comparison**: mean recorded rate vs. mean perceived
   insecurity, correlation, and a "perception gap" in standard deviations
   (perception z − recorded z).
3. **Time comparison**: both series indexed to 100 so unlike units can
   share one chart honestly.
4. **Explanatory model**: OLS on standardised variables (comparable
   coefficients), fitted with `numpy` — no scikit-learn needed.
5. **Example SQL** (`sql/queries.sql`) with the schema and equivalent
   queries: yearly trend, district ranking, perception gap, and gradients
   by victimisation, media, gender and age.

### Findings (from the simulated analysis)

- **The gap is real and measurable.** At district level, recorded crime
  and perception correlate at **r = 0.72**: related, but not the same
  thing. At individual level, the district's recorded rate correlates
  only **r = 0.25** with how unsafe a person feels.
- **Districts that feel worse than they record**: Gavia (gap **+1.40 z**;
  records 17.6 crimes/10k/month, feels 57.3/100) and Estero (**+1.14 z**;
  records just 12.8, feels 51.5). At the other end, Faro feels better
  than it records (**−0.85 z**).
- **Recorded crime falls; fear does not.** The mean recorded rate drops
  from **21.9 to 19.8** crimes per 10,000 residents/month between 2023
  and 2025 (**−9.6%**), while perceived insecurity stays flat
  (52.0 → 53.5 over the survey year). In the simulated city, 43.0% feel
  unsafe (Likert ≥ 4) despite the recorded improvement.
- **What predicts feeling unsafe is not, mainly, recorded crime.**
  Standardised coefficients (OLS, R² = 0.61): media consumption
  **+0.45**, victimisation in the last 12 months **+0.30**, visible
  disorder **+0.25**, institutional trust **−0.25**, knowing a victim
  **+0.20**, age **+0.19**, **district recorded-crime rate +0.17**,
  female **+0.15**, years in district **−0.06**.
- In raw means: victims score **63.5/100** vs. **50.9** for non-victims;
  heavy media consumers (>3.5 h/day) score **61.4** vs. **43.3** for
  light ones (<1.5 h). Women score **54.8** vs. men's **50.4** at similar
  victimisation: the gender gap in fear is not explained by measured
  victimisation.

### Limitations and biases (in the real world too)

- **Simulated data**: findings describe the hypothesis used to generate
  the data, not any city. The value is methodological.
- **Reporting ≠ victimisation ≠ crime that happened.** Records depend on
  victims reporting and institutions classifying; there is a "dark
  figure" no administrative series can see. That is why victimisation
  surveys exist.
- **Survey sampling**: a real study must discuss sampling frame,
  non-response (do fearful people answer more, or less?), interview mode
  and weighting. Here the sample is synthetic and proportional to
  district population.
- **Media and causality**: media consumption predicting fear does not
  prove it causes it; already-fearful people may seek more crime news.
  OLS describes association, not causation.
- **Ecological fallacy**: the district-level correlation (0.72) is far
  larger than the individual-level one (0.25). Aggregation inflates the
  relationship; inferring about people from district means is a classic
  error.
- **What counts as "disorder"** is socially constructed: visible cues
  (graffiti, closed shops, groups on the street) are read through codes
  of class, age and ethnicity. Measuring them without discussing that
  reproduces the bias under study.

### How to run

```bash
pip install -r requirements.txt
python src/generate_data.py   # regenerate the simulated CSVs (fixed seed)
python src/analysis.py        # tables and charts into outputs/
```

The simulated CSVs and charts are committed to the repo, so you can also
explore the results without running anything.

---

## Estructura del repo / Repository structure

```
inseguridad-percibida-vs-datos/
├── README.md                  # este documento / this document (ES/EN)
├── requirements.txt           # numpy, pandas, matplotlib
├── .gitignore
├── data/
│   ├── recorded_crime_by_district_month_simulated.csv   # 432 filas / rows
│   └── perception_survey_simulated.csv                  # 6.000 filas / rows
├── src/
│   ├── generate_data.py       # datos simulados, semilla fija / simulated data, fixed seed
│   └── analysis.py            # tablas + 3 gráficos / tables + 3 charts
├── sql/
│   └── queries.sql            # esquema y consultas / schema and queries
└── outputs/
    ├── district_summary.csv
    ├── monthly_trends.csv
    ├── ols_standardised_coefficients.csv
    ├── 01_recorded_vs_perceived_by_district.png
    ├── 02_trends_recorded_vs_perceived.png
    └── 03_what_predicts_perceived_insecurity.png
```

## Autor / Author

**Yvers Caruzo** — Data Product Manager & Data & Analytics Lead, sociólogo.
*Datos × Sociedad: los datos no hablan solos; hay que saber interrogarlos.*

Portfolio: https://muse.ai/s/portfolio-data-analyst-pxv7cxbgxyxm3xfxn/pes-U7HKznduNO_mAmv5pSFbfHf3B42PqdgcIU7i894
