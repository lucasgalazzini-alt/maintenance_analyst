> **Publishable GitHub version.** Anonymized data (technicians as `Tecnico_01`); no real company data is included in this repository.

# Maintenance Pipeline — Tractian → KPIs

A Data Engineering project with real industrial maintenance data,
anonymized for publication.

**Problem:** every week, the maintenance planner (PCM) downloads work
orders from the Tractian platform, cleans the file by hand, and builds
a dashboard to present maintenance KPIs to management and the company
owners.

**Goal:** automate that manual work with a reproducible, validated
Python pipeline, so the KPIs always come from the same data, with the
same rules.

## Data source

- Source: Tractian (work order export)
- Original format: `.txt`, UTF-16, TAB-separated
- Public sample period: November 2026 (`NOVEMBRO.csv` export)
- Public sample: 546 work orders
- Columns: ID, Title, Status, Asset, Location, Technicians, Category,
  Due Date, Total Estimated Hours, Total Recorded Hours

## Architecture

```
Tractian (export .txt, UTF-16 / TAB)
        │
        ▼
src/pipeline.py  (ETL: read → clean → validate → calculate KPIs)
        │
        ├── data/processed/os_limpo.csv        (1 row per work order)
        ├── data/processed/os_categorias.csv   (1 row per work order x category)
        ├── data/processed/kpis.json           (validated totals)
        └── data/processed/manutencao.db          (SQLite)
        │
        ▼
src/modelagem.py (dimensional model in SQLite)
        │
        ├── dim_ativo, dim_tecnico, dim_categoria, dim_tempo
        └── fct_ordem_servico, ponte_os_categoria
        │
        ▼
Dashboard / SQL (KPIs, Pareto, period comparison)
```

Details and decisions in [docs/arquitetura.md](docs/arquitetura.md)
(in Portuguese).

## How to run (with the public sample)

```bash
pip install -r requirements.txt

# 1. Pipeline — reads the anonymized sample (the default input) and
#    writes CSV + KPIs + SQLite to data/processed/ (git-ignored)
python3 src/pipeline.py

# 2. Dimensional model — reads data/processed/os_limpo.csv and writes
#    data/processed/modelo.db (also local, never versioned)
python3 src/modelagem.py

# 3. Data quality tests
python3 tests/test_pipeline.py

# To run with your real file (not versioned), put it in data/raw/
# and pass --input (without --input it runs the anonymized sample):
# python3 src/pipeline.py --input data/raw/your_file.txt
```

The output of step 1 goes to `data/processed/` (not versioned) and
is separate from the committed files in `data/sample/`, which are
ready to inspect without running anything: `kpis_amostra.json`,
`os_limpo_amostra.csv` and `os_categorias_amostra.csv`. The tests
check the sample files; if you ran step 1, they also check that the
generated `kpis.json` matches the sample.

## Project structure

```
├── LICENSE
├── README.md / README_EN.md
├── requirements.txt
├── dashboard/  # dashboard HTML (v2) — opens with the sample, GitHub Pages
│   ├── index.html
│   ├── chart.js
│   ├── chartjs-plugin-datalabels.js
│   └── xlsx.full.min.js
├── data/
│   ├── raw/        # real Tractian file — NOT versioned
│   ├── processed/  # pipeline output with real data — NOT versioned
│   └── sample/     # anonymized sample — versioned
│       ├── raw_amostra_anonimizada.txt
│       ├── os_limpo_amostra.csv
│       ├── os_categorias_amostra.csv
│       └── kpis_amostra.json
├── docs/
│   ├── arquitetura.md
│   ├── dicionario-dados.md
│   ├── aula-01-etl.md
│   ├── aula-02-modelagem.md
│   ├── guia-estudo.md
│   └── pipeline-linha-a-linha.md
├── src/
│   ├── pipeline.py          # production version
│   ├── pipeline_estudo.py   # commented version, for learning
│   └── modelagem.py         # dimensional model
└── tests/
    └── test_pipeline.py
```

> `.db` files are generated locally and never versioned
> (see `.gitignore`): step 2 writes `data/processed/modelo.db`.

## Short data dictionary

| Column | Type after cleaning | Rule |
|---|---|---|
| ID | integer | Work order key. No duplicates. |
| Título (Title) | text | Original text, trimmed. |
| Status | text | Concluída, Em Aberto, Em Espera, Em Progresso. |
| Ativo (Asset) | text | Equipment name. |
| Local (Location) | text | Plant area / sector. |
| Responsáveis (Technicians) | text | Names separated by commas; `-` becomes empty. |
| Categoria (Category) | text | Can hold several values, separated by commas. |
| Data de Vencimento (Due date) | date | From `DD/MM/YYYY` to a real date. |
| Total de Horas Estimadas (Estimated hours) | decimal | From `HH:MM:SS` to hours (e.g. 7.5). |
| Total de Horas Apontadas (Recorded hours) | decimal | From `HH:MM:SS` to hours. |

Full dictionary in [docs/dicionario-dados.md](docs/dicionario-dados.md)
(in Portuguese).

## Validated KPIs (sample, November 2026)

| KPI | Value |
|---|---|
| Total work orders | 546 |
| Completed | 446 (81.7%) |
| Open | 93 (17.0%) |
| On hold | 2 (0.4%) |
| In progress | 5 (0.9%) |
| Estimated hours | 357.02 h |
| Recorded hours | 1025.79 h |

Validation: the same totals come out of the pipeline with the real
file and with the anonymized sample. The tests in
`tests/test_pipeline.py` check the total, duplicates, dates, hours,
completion rate and anonymization.

## Dashboard (v2) — live, with the sample

**[Open the dashboard](https://lucasgalazzini-alt.github.io/maintenance_analyst/dashboard/)**

The dashboard (PCM PRO v5.0) is in `dashboard/` and opens already
loaded with the anonymized November sample, no upload needed:

- 546 work orders, 446 completed (81.7%)
- Period hours: **406 h** — 21 weekdays in November × 19h20 per day
  (the plant runs 05:00–00:20, production Monday–Friday; on
  Saturday only factory maintenance works)
- Tecnico_02: 172.07 h / 105 work orders, utilisation **42.4%**
- Freezing Tunnel: MTBF 76.1 h, availability 93.7%
- The 140 work orders without an asset are shown as **"Sem ativo"**,
  outside the critical-asset rankings, but counted in the totals

**Note — the dashboard counts technician hours differently from
the pipeline:** the dashboard gives the full hours of a work order
to every technician listed on it; the pipeline and the dimensional
model give everything to the first technician. That is why the
dashboard's per-technician hours add up to 1313.08h, 28% above the
real 1025.79h recorded. Tecnico_02 matches in both (172.07h / 105
work orders) because he is always the first technician when he
appears. Details in [docs/arquitetura.md](docs/arquitetura.md)
(in Portuguese), limitation 2. The emergency rate in the General
Report is 12.0% of completed hours (121.23h emergency out of
1009.27h) and the overall MTTR is 97.0 min (121.23h / 75 completed
emergency work orders) — each work order counts once, even when it
has both Mechanical and Electrical emergency work.

The **CARREGAR EXCEL** (upload Excel) button still works: you can
upload a `.xlsx` with the same columns and see its KPIs. Only the
anonymized sample is published here — no real data.

## What changed in the new sample (v1.1)

v1.0 used November 1–7 (170 work orders). v1.1 uses the full
November export (546 work orders). The new file is not just the old
sample made bigger: 8 work orders from v1.0 are no longer in the
export, and Tractian changed a few things in the format. None of
that is hidden — it is all counted in the `kpis.json` validation:

- **Dates:** the format changed from `DD/MM/YYYY` to
  `YYYY-MM-DD HH:MM` (e.g. `2026-11-30 23:59`). The pipeline accepts
  both formats and drops the time. Valid due dates run from
  2026-10-27 to 2026-12-30 (419 in November, 5 in October, 5 in
  December). **117 work orders have no due date** (`-` in the file).
- **Estimated hours:** **373 work orders have no estimated hours**
  (`-`). The 357.02 h total sums only the 173 that have a value.
  In the pipeline, `-` becomes 0.0 and is counted as
  `sem_horas_estimadas`.
- **Recorded hours:** **96 work orders have no recorded hours**
  (`-`): the 93 open ones, the 2 on hold and 1 in progress. Every
  completed work order has recorded hours.
- **Asset:** **140 work orders report no asset** (`-`). In the
  dimensional model, `-` appears as one `dim_ativo` row with 140
  work orders; the largest real asset is the Hamburger Freezing
  Tunnel (43 work orders).
- **Technician:** 36 work orders have no technician (`-`), up from 6 in v1.0.
- **Categories:** 22 distinct categories (was 17). 99 work orders
  have more than one category (98 with 2 and 1 with 3), so the
  exploded table has 646 rows.

## Anonymization note

The real data (technician names and the company name) are **not** in
this repository. The public sample was anonymized as follows:

- Each technician name was replaced by a consistent code, in
  alphabetical order: the first name alphabetically became
  `Tecnico_01`, the second `Tecnico_02`, and so on, up to
  `Tecnico_20`. (In v1.0 the order was by frequency; in v1.1 it
  changed to alphabetical, so the code does not depend on the
  sample size.)
- Team labels in the Technicians field received the same treatment.
- Two titles contained first names and were anonymized the same way.
- `-` in Technicians stays as missing data.
- Numbers, dates, assets, locations, categories and hours were **not**
  changed, so the sample KPIs are identical to the real file's KPIs.
- The real → code mapping was **not** saved in the repository.

## Next steps

- [ ] Answer the open question: does a work order with 2 categories
  count in both categories or only in the main one? (today: in both,
  in the exploded table; in the main-category count, only in the first)
- [ ] Calculate MTBF, MTTR and availability from emergency stops,
  with the same rule as the dashboard
- [x] Dashboard with the sample loading automatically (v2.0):
  `dashboard/` opens with the 546 work orders, period hours 406 h
  and "Sem ativo" outside the rankings — published on GitHub Pages
- [ ] Weekly scheduling (e.g. scheduled run + execution log)

## License

MIT — see [LICENSE](LICENSE).
