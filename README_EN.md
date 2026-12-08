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
- Public sample period: November 1–7, 2026
- Public sample: 170 work orders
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

# 1. Pipeline — reads the anonymized sample, writes CSV + KPIs + SQLite
python3 src/pipeline.py \
  --input data/sample/raw_amostra_anonimizada.txt \
  --output-dir data/sample/output_amostra

# 2. Dimensional model
python3 src/modelagem.py \
  --input data/sample/os_limpo_amostra.csv \
  --db data/sample/modelo_amostra.db

# 3. Data quality tests
python3 tests/test_pipeline.py

# To run with the real file (not versioned), without --input:
# python3 src/pipeline.py
```

The files in `data/sample/` are ready to inspect without running
anything: `kpis_amostra.json`, `os_limpo_amostra.csv` and
`os_categorias_amostra.csv`.

## Project structure

```
├── LICENSE
├── README.md / README_EN.md
├── requirements.txt
├── data/
│   ├── raw/        # real Tractian file — NOT versioned
│   ├── processed/  # pipeline output with real data — NOT versioned
│   └── sample/     # anonymized sample — versioned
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

## Validated KPIs (sample, November 1–7, 2026)

| KPI | Value |
|---|---|
| Total work orders | 170 |
| Completed | 136 (80.0%) |
| Open | 31 (18.2%) |
| On hold | 2 (1.2%) |
| In progress | 1 (0.6%) |
| Estimated hours | 339.63 h |
| Recorded hours | 303.90 h |

Validation: the same totals come out of the pipeline with the real
file and with the anonymized sample. The tests in
`tests/test_pipeline.py` check the total, duplicates, dates, hours,
completion rate and anonymization.

## Anonymization note

The real data (technician names and the company name) are **not** in
this repository. The public sample was anonymized as follows:

- Each technician name was replaced by a consistent code, ranked by
  individual frequency (including work orders with more than one
  technician): the most frequent became `Tecnico_01`, the second
  `Tecnico_02`, and so on, up to `Tecnico_18`.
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
- [ ] Feed the dashboard with the JSON generated by the pipeline
- [ ] Weekly scheduling (e.g. scheduled run + execution log)

## License

MIT — see [LICENSE](LICENSE).
