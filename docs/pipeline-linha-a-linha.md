# Pipeline explicado linha por linha — para estudar

Arquivo para estudar: `src/pipeline_estudo.py`
Arquivo de produção: `src/pipeline.py` (mesma lógica, mais compacto)

Como usar este guia: leia um bloco, depois abra o código e ache as
linhas daquele bloco. Não precisa decorar, precisa entender o porquê.

## O mapa do pipeline em 1 frase

> Ler o arquivo do Tractian → limpar → calcular KPIs → salvar limpo.

Isso se chama **ETL**: Extract, Transform, Load.

---

## Bloco 0 — Imports e caminhos (Passos 1 a 8)

**O que é:** preparar as ferramentas e dizer onde estão os arquivos.

- `import pandas as pd` — pandas é o Excel do Python. Tudo vira tabela.
- `import json` — para salvar os KPIs num arquivo organizado.
- `from pathlib import Path` — para montar caminhos de pasta sem errar.
- `PASTA_PROJETO = Path(__file__).resolve().parent.parent` — acha a pasta
  do projeto a partir deste arquivo, sem depender de onde você rodou.
- `ARQUIVO_ENTRADA` — o `.txt` original do Tractian, na versão pública
  em `data/sample/raw_amostra_anonimizada.txt` (a amostra anonimizada;
  o arquivo real, não versionado, ficaria em `data/raw/`).
- `PASTA_SAIDA` — `data/processed_estudo/`, onde vai o resultado limpo
  da versão de estudo. É uma pasta separada da produção
  (`data/processed/`), de propósito: o `kpis.json` da versão de
  estudo é menor (6 chaves, sem a chave `validacao`) e, se fosse
  para a mesma pasta, apagaria o `kpis.json` completo da produção.
- `COLUNAS_OBRIGATORIAS` — lista das 10 colunas que não podem faltar,
  incluindo as 5 que o seu dashboard exige (Ativo, Categoria, Status,
  Total de Horas Apontadas e Responsáveis).

**Para lembrar:** se o caminho estiver errado, o erro aparece aqui,
logo no começo. Isso é bom.

## Bloco 1 — EXTRACT: ler o arquivo (Passos 9 a 15)

**O que é:** pegar o dado como ele veio, sem mudar nada ainda.

- `pd.read_csv(..., sep="\t", encoding="utf-16", dtype=str)` — lê o arquivo.
  - `sep="\t"` = separado por TAB, não por vírgula.
  - `encoding="utf-16"` = formato que o Tractian exporta.
  - `dtype=str` = lê tudo como texto primeiro, para não quebrar data e hora.
- `df.columns = [c.lstrip(...).strip() ...]` — limpa o nome das colunas.
  Tira um caractere invisível (BOM) e espaços.
- `faltando = [c for c in ... if c not in df.columns]` — verifica se falta
  alguma coluna obrigatória.
- `if faltando: raise SystemExit(...)` — se faltar, para tudo.
  Melhor parar com erro claro do que gerar KPI errado.

**Resultado esperado:** `Linhas lidas: 546`.

## Bloco 2 — TRANSFORM: limpar (Passos 16 a 28)

**O que é:** transformar dado sujo em dado confiável. É aqui que está
90% do trabalho de engenharia de dados.

### ID
- `pd.to_numeric(df["ID"], errors="coerce")` — vira número. Se não for
  número, vira vazio em vez de quebrar.
- `dropna(subset=["ID"])` — joga fora linha sem ID.
- `astype(int)` — vira número inteiro.
- `drop_duplicates(subset=["ID"])` — tira OS repetida. ID é a chave:
  uma OS, um ID.

### Texto
- `.str.strip()` — tira espaço do começo e do fim. É o ARRUMAR do Excel.
- `df.loc[df["Responsáveis"] == "-", "Responsáveis"] = ""` — `-` não é
  uma pessoa. É dado ausente, então vira vazio.

### Data
- `pd.to_datetime(df["Data de Vencimento"], format="%d/%m/%Y")` —
  transforma o texto `07/11/2026` em data de verdade.
- No export de novembro o formato mudou para `AAAA-MM-DD HH:MM`
  (`2026-11-30 23:59`). Por isso o código tenta o formato antigo
  primeiro e, para o que sobrar (exceto `-`), o formato novo.
- `.dt.date` — fica só a data, sem hora.
- `-` vira data vazia e entra na validação (117 OS na amostra).

### Horas
- Função `horas_para_decimal("07:30:00")` devolve `7.5`.
  - `split(":")` quebra em `["07", "30", "00"]`.
  - Horas + minutos/60 + segundos/3600.
- `.map(horas_para_decimal)` — aplica essa função em cada linha.
- Se o valor for `-` (hora ausente), a função devolve `0.0` e a
  validação conta quantas linhas estavam assim (373 estimadas e
  96 apontadas na amostra). Sem esse tratamento, `int("-")` quebraria.

**Por que converter?** Texto `07:30:00` não soma. Número `7.5` soma.

### Categoria
- `str(c).split(",")` — quebra `Ajuste, Apoio` em uma lista com 2 itens.
- `categoria_principal` — só o primeiro item. Serve para contar cada
  OS uma vez.
- `n_categorias` — quantas categorias a OS tem. Se for 2, ela vai
  aparecer 2 vezes na tabela explodida.

## Bloco 3 — KPIs: calcular (Passos 29 a 35)

**O que é:** responder perguntas com os dados limpos, não com número fixo.

- `total_os = len(df)` — número de linhas = número de OS.
- `(df["Status"] == "Concluída").sum()` — conta só as concluídas.
  `==` devolve Verdadeiro/Falso por linha, `sum()` soma os Verdadeiros.
- `taxa_conclusao = concluidas / total * 100` — porcentagem.
- `df["horas_estimadas"].sum()` — soma a coluna inteira.
- `kpis = {...}` — guarda tudo num dicionário: chave e valor.
  Atenção: o `kpis.json` da versão de estudo é menor que o da
  produção — tem 6 chaves (total, concluídas, taxa, horas e status)
  e não tem a chave `validacao` nem `horas_por_local` ou
  `os_por_*`. Por isso ele vai para `data/processed_estudo/` e
  não para `data/processed/`: para conferir a validação, use o
  `kpis.json` da produção (ou o `kpis_amostra.json` commitado).

**Números que têm que bater:**
- Total: 546
- Concluídas: 446 (81,7%)
- Horas estimadas: 357,02h
- Horas apontadas: 1025,79h

Se bater, o pipeline leu os mesmos dados que você tratava na mão.

## Bloco 4 — LOAD: salvar (Passos 36 a 42)

**O que é:** guardar o resultado limpo para usar depois.

- `df_limpo = df[colunas_saida].sort_values("ID")` — escolhe as colunas
  finais e ordena por ID.
- `.to_csv(..., index=False, encoding="utf-8")` — salva em CSV padrão.
  `index=False` = não salva o número da linha do pandas.
- `.explode("categorias_lista")` — uma OS com 2 categorias vira 2 linhas.
  É assim que se conta categoria sem errar o total.
  546 OS viram 646 linhas nessa tabela.
- `json.dumps(kpis, indent=2)` — salva os KPIs em JSON, bonitinho.
- `print("Pronto! ...")` — confirma que rodou até o fim.

## Glossário simples

- **DataFrame (df):** tabela do pandas. Linha = uma OS. Coluna = um campo.
- **dtype:** tipo do dado. `str` = texto, `int` = inteiro, `float` = decimal.
- **NaN / vazio:** dado ausente. A gente trata, não ignora escondido.
- **Chave:** coluna que identifica a linha. Aqui é o ID.
- **Dicionário:** `{"total": 546}`. Chave à esquerda, valor à direita.
- **Função:** bloco com nome que recebe algo e devolve algo.
  Ex: `horas_para_decimal("07:30:00")` devolve `7.5`.

## Como estudar

1. Rode: `python3 src/pipeline_estudo.py`
2. Leia a saída no terminal e confira os 4 números.
3. Abra `data/processed_estudo/os_limpo.csv` e ache a OS 47973.
   Ela tem 2 categorias. Veja como ela aparece em `os_categorias.csv`.
4. Mude uma coisa de cada vez e rode de novo. Ex: troque o `print`
   da taxa para mostrar também as em aberto.
5. Se der erro, leia a última linha do erro. Ela diz o arquivo e a
   linha onde parou. Me manda essa linha que a gente resolve junto.

## Próxima aula

Aula 2 — Modelo dimensional: transformar `os_limpo.csv` em
`dim_ativo`, `dim_tecnico` e `fct_ordem_servico`, e responder em SQL:
qual ativo mais gera corretiva, e qual técnico mais aponta horas?
