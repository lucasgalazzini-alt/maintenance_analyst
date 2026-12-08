> **Versão publicável para o GitHub.** Dados anonimizados (técnicos como `Tecnico_01`); nenhum dado real da empresa processadora de alimentos está neste repositório.

# Pipeline de Manutenção — Tractian → KPIs

Projeto de Engenharia de Dados com dados reais de manutenção industrial,
anonimizados para publicação.

**Problema:** toda semana, o PCM baixa as ordens de serviço (OS) da
plataforma Tractian, trata o arquivo manualmente e monta um dashboard
para apresentar os KPIs de manutenção à gerência e à direção da empresa.

**Objetivo:** automatizar esse tratamento manual com um pipeline em
Python, reprodutível e validado, para que os KPIs saiam sempre dos
mesmos dados, com as mesmas regras.

## Fonte de dados

- Origem: Tractian (export de ordens de serviço)
- Formato original: `.txt`, UTF-16, separado por TAB
- Período da amostra pública: 1 a 7 de novembro de 2026
- Amostra pública: 170 ordens de serviço
- Colunas: ID, Título, Status, Ativo, Local, Responsáveis, Categoria,
  Data de Vencimento, Total de Horas Estimadas, Total de Horas Apontadas

## Arquitetura

```
Tractian (export .txt, UTF-16 / TAB)
        │
        ▼
src/pipeline.py  (ETL: ler → limpar → validar → calcular KPIs)
        │
        ├── data/processed/os_limpo.csv        (1 linha por OS)
        ├── data/processed/os_categorias.csv   (1 linha por OS x categoria)
        ├── data/processed/kpis.json           (totais validados)
        └── data/processed/manutencao.db          (SQLite)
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

## Como rodar (com a amostra pública)

```bash
pip install -r requirements.txt

# 1. Pipeline — lê a amostra anonimizada e gera CSV + KPIs + SQLite
python3 src/pipeline.py \
  --input data/sample/raw_amostra_anonimizada.txt \
  --output-dir data/sample/output_amostra

# 2. Modelagem dimensional
python3 src/modelagem.py \
  --input data/sample/os_limpo_amostra.csv \
  --db data/sample/modelo_amostra.db

# 3. Testes de qualidade
python3 tests/test_pipeline.py

# Para rodar com o seu arquivo real (não versionado), coloque-o em
# data/raw/ e rode com --input:
# python3 src/pipeline.py --input data/raw/seu_arquivo.txt
```

Os arquivos em `data/sample/` já estão prontos para conferir sem rodar
nada: `kpis_amostra.json`, `os_limpo_amostra.csv` e
`os_categorias_amostra.csv`.

## Estrutura de pastas

```
├── LICENSE
├── README.md / README_EN.md
├── requirements.txt
├── data/
│   ├── raw/        # arquivo real do Tractian — NÃO versionado
│   ├── processed/  # saída do pipeline com dados reais — NÃO versionado
│   └── sample/     # amostra anonimizada — versionada
│       ├── raw_amostra_anonimizada.txt
│       ├── os_limpo_amostra.csv
│       ├── os_categorias_amostra.csv
│       ├── kpis_amostra.json
│       └── modelo_amostra.db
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

## Dicionário resumido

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

## KPIs validados (amostra, 1 a 7 de novembro de 2026)

| KPI | Valor |
|---|---|
| Total de OS | 170 |
| Concluídas | 136 (80,0%) |
| Em Aberto | 31 (18,2%) |
| Em Espera | 2 (1,2%) |
| Em Progresso | 1 (0,6%) |
| Horas estimadas | 339,63 h |
| Horas apontadas | 303,90 h |

Validação: os mesmos totais saem do pipeline com o arquivo real e
com a amostra anonimizada. Os testes em `tests/test_pipeline.py`
conferem total, duplicatas, datas, horas, taxa de conclusão e
anonimização.

## Nota de anonimização

Os dados reais (nomes de técnicos e da empresa) **não** estão neste
repositório. A amostra pública foi anonimizada assim:

- Cada nome de responsável foi substituído por um código consistente,
  por frequência de aparição individual (incluindo OS com mais de um
  responsável): o mais frequente virou `Tecnico_01`, o segundo
  `Tecnico_02`, e assim por diante, até `Tecnico_18`.
- Rótulos de equipe no campo Responsáveis receberam o mesmo tratamento.
- Dois títulos continham prenomes e foram anonimizados da mesma forma.
- `-` em Responsáveis continua como dado ausente.
- Números, datas, ativos, locais, categorias e horas **não foram
  alterados**, por isso os KPIs da amostra são idênticos aos do arquivo
  real.
- O mapa real → código **não** foi salvo no repositório.

## Próximos passos

- [ ] Responder a pergunta em aberto: OS com 2 categorias conta nas
  duas categorias ou só na principal? (hoje: nas duas, na tabela
  explodida; na contagem por categoria principal, só na primeira)
- [ ] Calcular MTBF, MTTR e disponibilidade a partir das paradas
  emergenciais, com a mesma regra do dashboard
- [ ] Alimentar o dashboard com o JSON gerado pelo pipeline
- [ ] Orquestração semanal (ex: agendamento + log de execução)

## Licença

MIT — ver [LICENSE](LICENSE).
