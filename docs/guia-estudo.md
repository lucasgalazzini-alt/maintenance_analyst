# Guia de estudo — 5 aulas para dominar este projeto

Como usar: faça uma aula por vez, na ordem. Cada aula tem objetivo,
o que ler, um exercício prático e como saber que você aprendeu.
Tempo sugerido: 1 a 2 horas por aula, com o código aberto do lado.

Exemplos usam a amostra anonimizada (`Tecnico_01`, etc.).

## Aula 1 — ETL: do Tractian ao CSV limpo

- **Objetivo:** entender Extract, Transform e Load, e por que o arquivo
  original dá trabalho (UTF-16, TAB, horas em texto, categoria múltipla).
- **Ler:** `docs/aula-01-etl.md` e `docs/pipeline-linha-a-linha.md`.
- **Código:** `src/pipeline_estudo.py` (versão comentada) e
  `src/pipeline.py` (versão de produção).
- **Exercício:** rode `python3 src/pipeline_estudo.py` e confira os 4
  números: 546 OS, 446 concluídas (81,7%), 357,02h estimadas, 1025,79h
  apontadas. Depois abra `data/processed/os_limpo.csv` e ache uma OS
  com 2 categorias. Veja como ela aparece em `os_categorias.csv`.
- **Aprendeu se:** conseguir explicar, sem olhar, por que hora vira
  decimal e por que categoria precisa de tabela explodida.

## Aula 2 — Modelagem dimensional: dim e fct

- **Objetivo:** entender dimensão, fato, chave primária e estrangeira,
  e por que separar as tabelas.
- **Ler:** `docs/aula-02-modelagem.md` e `docs/arquitetura.md`
  (decisões 3, 4 e 8).
- **Código:** `src/modelagem.py`.
- **Exercício:** rode `python3 src/modelagem.py` e responda em SQL:
  qual ativo tem mais OS? Quantas horas o `Tecnico_01` apontou?
  (Respostas no fim da Aula 2.)
- **Aprendeu se:** conseguir desenhar, num papel, as 5 tabelas e as
  setas entre elas, e explicar o que é a tabela ponte.

## Aula 3 — Testes de qualidade de dados

- **Objetivo:** entender que pipeline bom é pipeline que se verifica
  sozinho, e que teste de dados é diferente de teste de código.
- **Ler:** `tests/test_pipeline.py` (os comentários explicam cada teste).
- **Código:** `tests/test_pipeline.py`.
- **Exercício:** rode `python3 tests/test_pipeline.py` (tem que passar
  tudo). Depois quebre uma coisa de propósito: mude um ID no CSV da
  amostra para repetir outro ID e rode de novo. Veja o teste falhar.
  Desfaça a mudança.
- **Aprendeu se:** conseguir criar um teste novo sozinho, por exemplo:
  "nenhuma OS concluída pode ter 0 horas apontadas" — e dizer se ele
  passa ou falha na amostra, e por quê.

## Aula 4 — SQL para KPIs

- **Objetivo:** responder perguntas de negócio com SQL, sem abrir o Excel.
- **Ler:** as 3 consultas no final de `src/modelagem.py`.
- **Código:** `src/modelagem.py` (constante `CONSULTAS_EXEMPLO`).
- **Exercício:** no SQLite (`python3` + `sqlite3` ou DB Browser),
  responda: (a) horas apontadas por local; (b) OS por categoria
  usando a tabela ponte (não a categoria principal); (c) taxa de
  conclusão por dia. Compare (b) com a contagem por categoria
  principal e explique a diferença.
- **Aprendeu se:** conseguir escrever um `JOIN` + `GROUP BY` sem copiar,
  e explicar por que o total por categoria na ponte soma 646, não 546.

## Aula 5 — GitHub e README

- **Objetivo:** transformar o projeto local num portfólio público,
  sem vazar dados reais.
- **Ler:** `README.md`, `README_EN.md`, `docs/dicionario-dados.md` e
  este guia.
- **Exercício:** (1) confira que `data/raw/` e `data/processed/` estão
  no `.gitignore` e que `data/sample/` não está; (2) leia o README
  como se fosse um recrutador e anote 3 dúvidas que ele teria;
  (3) escreva, com suas palavras, um parágrafo "Sobre o projeto"
  para o LinkedIn.
- **Aprendeu se:** conseguir explicar o projeto em 1 minuto: problema,
  fonte, o que o pipeline faz, como foi validado e qual foi o impacto.

## Ordem de leitura recomendada (resumo)

1. `README.md`
2. `docs/aula-01-etl.md`
3. `src/pipeline_estudo.py` + `docs/pipeline-linha-a-linha.md`
4. `docs/aula-02-modelagem.md`
5. `src/modelagem.py`
6. `tests/test_pipeline.py`
7. `docs/dicionario-dados.md` + `docs/arquitetura.md`
8. `README_EN.md` (para treinar o inglês técnico)
