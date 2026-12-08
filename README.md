# 🔧 maintenance_analyst — Pipeline de Manutenção: Tractian → KPIs

> **Do export manual no Excel ao pipeline automático: toda segunda, o PCM baixava as ordens de serviço do Tractian, tratava à mão e montava o dashboard. Este projeto automatiza esse trabalho com um pipeline em Python, reprodutível e testado.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://www.python.org/)
[![Testes](https://img.shields.io/badge/testes-19%2F19%20passando-brightgreen)](tests/test_pipeline.py)
[![Licença](https://img.shields.io/badge/licen%C3%A7a-MIT-green)](LICENSE)
[![Dashboard ao vivo](https://img.shields.io/badge/dashboard-ao%20vivo-orange)](https://lucasgalazzini-alt.github.io/maintenance_analyst/dashboard/)
[![Versão](https://img.shields.io/badge/vers%C3%A3o-v2.1-blueviolet)](https://github.com/lucasgalazzini-alt/maintenance_analyst)

**[▶️ Abrir o dashboard ao vivo](https://lucasgalazzini-alt.github.io/maintenance_analyst/dashboard/)** · **[📂 Ver o repositório](https://github.com/lucasgalazzini-alt/maintenance_analyst)** · [🇬🇧 English version](https://github.com/lucasgalazzini-alt/maintenance_analyst/blob/main/README_EN.md)

> **Sobre os dados:** projeto com dados reais de manutenção industrial, **anonimizados para publicação**. Técnicos aparecem como `Tecnico_01` a `Tecnico_20` e nenhum dado real da empresa está neste repositório. A amostra pública é o export de novembro de 2026.

---

## 📊 KPIs da amostra — novembro de 2026

| KPI | Valor |
|---|---|
| 📋 Total de OS | **546** |
| ✅ Concluídas | **446 (81,7%)** |
| 🕐 Em Aberto | 93 (17,0%) |
| ⏸️ Em Espera | 2 (0,4%) |
| ▶️ Em Progresso | 5 (0,9%) |
| 🕑 Horas estimadas | 357,02 h |
| ⏱️ Horas apontadas | 1.025,79 h |

Os mesmos totais saem do pipeline com o arquivo real e com a amostra anonimizada. Os testes em `tests/test_pipeline.py` conferem total, duplicatas, datas, horas, taxa de conclusão e anonimização — **19 de 19 passando**.

---

## 🖥️ O dashboard

O dashboard (PCM PRO v5.0) está em `dashboard/` e abre já carregando a amostra anonimizada de novembro, sem precisar de upload. Ele também está publicado no GitHub Pages:

**[▶️ Abrir o dashboard ao vivo](https://lucasgalazzini-alt.github.io/maintenance_analyst/dashboard/)**

![Visão Geral do dashboard](print-visao-geral.png)

![Time Técnico do dashboard](print-time-tecnico.png)

![Análise de Falhas do dashboard](print-analise-falhas.png)

Destaques da amostra no dashboard:

- **Horas do período: 406 h** — 21 dias úteis em novembro × 19h20 por dia (a empresa trabalha das 05:00 às 00:20, produção de segunda a sexta; no sábado só trabalha a manutenção)
- **Tecnico_02: 172,07 h / 105 OS, utilização 42,4%**
- **Túnel de Congelamento Hambúrguer: MTBF 76,1 h, disponibilidade 93,7%** — MTBF, MTTR e disponibilidade são calculados no dashboard, a partir das 406 h do período e só com OS emergenciais; o pipeline não calcula esses três indicadores
- As **140 OS sem ativo** aparecem como **"Sem ativo"**, fora dos rankings de ativos críticos, mas contadas nos totais
- O botão **CARREGAR EXCEL** continua funcionando: dá para subir um `.xlsx` com as mesmas colunas e ver os KPIs dele

> ⚠️ **Atenção — o dashboard conta horas por técnico diferente do pipeline:** o dashboard dá as horas inteiras da OS a cada técnico listado nela; o pipeline e a modelagem dão tudo ao primeiro responsável. Por isso a soma das horas por técnico no dashboard é 1.313,08 h, 28% acima das 1.025,79 h reais apontadas. O Tecnico_02 coincide nos dois (172,07 h / 105 OS) porque ele é sempre o primeiro quando aparece. A taxa emergencial do Relatório Geral é 12,0% das horas concluídas (121,23 h emergenciais de 1.009,27 h) e o MTTR geral é 97,0 min (121,23 h / 75 OS emergenciais concluídas) — cada OS conta uma só vez, mesmo quando tem Mecânica e Elétrica juntas. Detalhes em [docs/arquitetura.md](docs/arquitetura.md), limitação 2.

---

## 🎯 O problema

Toda semana, o PCM baixa as ordens de serviço (OS) da plataforma Tractian, trata o arquivo manualmente e monta um dashboard para apresentar os KPIs de manutenção à gerência e à direção da empresa.

**O objetivo:** automatizar esse tratamento manual com um pipeline em Python, reprodutível e validado, para que os KPIs saiam sempre dos mesmos dados, com as mesmas regras.

## 📥 Fonte de dados

- **Origem:** Tractian (export de ordens de serviço)
- **Formato original:** `.txt`, UTF-16, separado por TAB
- **Período da amostra pública:** novembro de 2026 (arquivo `NOVEMBRO.csv`)
- **Amostra pública:** 546 ordens de serviço
- **Colunas:** ID, Título, Status, Ativo, Local, Responsáveis, Categoria, Data de Vencimento, Total de Horas Estimadas, Total de Horas Apontadas

## 🏗️ Arquitetura

```
Tractian (export .txt, UTF-16 / TAB)
        │
        ▼
src/pipeline.py  (ETL: ler → limpar → validar → calcular KPIs)
        │
        ├── data/processed/os_limpo.csv        (1 linha por OS)
        ├── data/processed/os_categorias.csv   (1 linha por OS x categoria)
        ├── data/processed/kpis.json           (totais validados)
        └── data/processed/manutencao.db       (SQLite)
        │
        ▼
src/modelagem.py (modelo dimensional em SQLite)
        │
        ├── dim_ativo, dim_tecnico, dim_categoria, dim_tempo
        └── fct_ordem_servico, ponte_os_categoria
        │
        ▼
Dashboard / SQL (KPIs, Pareto, comparativo de períodos)
```

Detalhes e decisões em [docs/arquitetura.md](docs/arquitetura.md).

## 🚀 Como rodar (com a amostra pública)

```bash
pip install -r requirements.txt

# 1. Pipeline — lê a amostra anonimizada (entrada padrão) e gera
#    CSV + KPIs + SQLite em data/processed/ (pasta ignorada pelo git)
python3 src/pipeline.py

# 2. Modelagem dimensional — lê data/processed/os_limpo.csv e gera
#    data/processed/modelo.db (também local, nunca versionado)
python3 src/modelagem.py

# 3. Testes de qualidade
python3 tests/test_pipeline.py

# Para rodar com o seu arquivo real (não versionado), coloque-o em
# data/raw/ e rode com --input:
# python3 src/pipeline.py --input data/raw/seu_arquivo.txt
```

A saída do passo 1 vai para `data/processed/` (não versionada) e é separada dos arquivos commitados em `data/sample/`, que já estão prontos para conferir sem rodar nada: `kpis_amostra.json`, `os_limpo_amostra.csv` e `os_categorias_amostra.csv`. Os testes conferem os arquivos da amostra; se você rodou o passo 1, eles também conferem se o `kpis.json` gerado bate com o da amostra.

## 📁 Estrutura de pastas

```
├── LICENSE
├── README.md / README_EN.md
├── requirements.txt
├── dashboard/  # dashboard HTML (v2) — abre com a amostra, GitHub Pages
│   ├── index.html
│   ├── chart.js
│   ├── chartjs-plugin-datalabels.js
│   └── xlsx.full.min.js
├── data/
│   ├── raw/        # arquivo real do Tractian — NÃO versionado
│   ├── processed/  # saída do pipeline com dados reais — NÃO versionado
│   └── sample/     # amostra anonimizada — versionada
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
│   ├── pipeline.py          # produção
│   ├── pipeline_estudo.py   # versão comentada, para estudar
│   └── modelagem.py         # modelo dimensional
└── tests/
    └── test_pipeline.py
```

> Bancos `.db` são gerados localmente e nunca versionados (ver `.gitignore`): o passo 2 gera `data/processed/modelo.db`.

## 📖 Dicionário resumido

| Coluna | Tipo após limpeza | Regra |
|---|---|---|
| ID | inteiro | Chave da OS. Sem duplicata. |
| Título | texto | Texto original, sem espaços extras. |
| Status | texto | Concluída, Em Aberto, Em Espera, Em Progresso. |
| Ativo | texto | Nome do equipamento. |
| Local | texto | Área/setor da planta. |
| Responsáveis | texto | Nomes separados por vírgula; `-` vira vazio. |
| Categoria | texto | Pode ter várias, separadas por vírgula. |
| Data de Vencimento | data | De `DD/MM/AAAA` para data. |
| Total de Horas Estimadas | decimal | De `HH:MM:SS` para horas (ex: 7,5). |
| Total de Horas Apontadas | decimal | De `HH:MM:SS` para horas. |

Dicionário completo em [docs/dicionario-dados.md](docs/dicionario-dados.md).

## 🔍 O que a amostra nova tem de diferente (v1.1)

A v1.0 usava 1 a 7 de novembro (170 OS). A v1.1 usa o export de novembro inteiro (546 OS). O arquivo novo não é só a amostra antiga maior: 8 OS da v1.0 não estão mais no export, e o Tractian mudou algumas coisas no formato. Nada disso foi escondido — está tudo contado na validação do `kpis.json`:

- **📅 Datas:** o formato mudou de `DD/MM/AAAA` para `AAAA-MM-DD HH:MM` (ex: `2026-11-30 23:59`). O pipeline aceita os dois formatos e descarta a hora. Vencimentos válidos vão de 27/10/2026 a 30/12/2026 (419 em novembro, 5 em outubro, 5 em dezembro). **117 OS não têm data de vencimento** (`-` no arquivo).
- **⏱️ Horas estimadas:** **373 OS não têm horas estimadas** (`-`). O total de 357,02 h soma só as 173 OS que têm o valor. No pipeline, `-` vira 0,0 e entra na validação como `sem_horas_estimadas`.
- **⏱️ Horas apontadas:** **96 OS não têm horas apontadas** (`-`): as 93 em aberto, as 2 em espera e 1 em progresso. Toda OS concluída tem horas apontadas.
- **🔧 Ativo:** **140 OS não informam o ativo** (`-`). Na modelagem, `-` aparece como uma linha de `dim_ativo` com 140 OS; o maior ativo de verdade é o Túnel de Congelamento Hambúrguer (43 OS).
- **👤 Responsável:** 36 OS sem responsável (`-`), contra 6 na v1.0.
- **🏷️ Categorias:** 22 categorias distintas (eram 17). 99 OS têm mais de uma categoria (98 com 2 e 1 com 3), por isso a tabela explodida tem 646 linhas.

## 🔒 Nota de anonimização

Os dados reais (nomes de técnicos e da empresa) **não** estão neste repositório. A amostra pública foi anonimizada assim:

- Cada nome de responsável foi substituído por um código consistente, em ordem alfabética: o primeiro nome na ordem alfabética virou `Tecnico_01`, o segundo `Tecnico_02`, e assim por diante, até `Tecnico_20`. (Na v1.0 a ordem era por frequência; na v1.1 mudou para alfabética, para o código não depender do tamanho da amostra.)
- Rótulos de equipe no campo Responsáveis receberam o mesmo tratamento.
- Dois títulos continham prenomes e foram anonimizados da mesma forma.
- `-` em Responsáveis continua como dado ausente.
- Números, datas, ativos, locais, categorias e horas **não foram alterados**, por isso os KPIs da amostra são idênticos aos do arquivo real.
- O mapa real → código **não** foi salvo no repositório.

## 📚 Estudar o projeto, passo a passo

Quer entender como o pipeline funciona, linha por linha? Comece por aqui:

- **[docs/guia-estudo.md](docs/guia-estudo.md)** — guia de estudo, com as aulas e os exercícios
- **[docs/pipeline-linha-a-linha.md](docs/pipeline-linha-a-linha.md)** — o pipeline explicado passo a passo (42 passos, em 4 etapas: Extract, Transform, KPIs, Load)
- **[docs/aula-01-etl.md](docs/aula-01-etl.md)** — Aula 1: ETL
- **[docs/aula-02-modelagem.md](docs/aula-02-modelagem.md)** — Aula 2: modelagem dimensional (6 tabelas)

## ✅ Próximos passos

- [ ] Responder a pergunta em aberto: OS com 2 categorias conta nas duas categorias ou só na principal? (hoje: nas duas, na tabela explodida; na contagem por categoria principal, só na primeira)
- [ ] Calcular MTBF, MTTR e disponibilidade no pipeline, a partir das paradas emergenciais, com a mesma regra do dashboard
- [x] Dashboard com a amostra carregando sozinha (v2.0): `dashboard/` abre com os 546 OS, Horas Período 406 h e "Sem ativo" fora dos rankings — publicado no GitHub Pages
- [ ] Orquestração semanal (ex: agendamento + log de execução)

## 📄 Licença

MIT — ver [LICENSE](LICENSE).
