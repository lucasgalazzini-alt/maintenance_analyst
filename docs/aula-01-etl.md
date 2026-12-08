# Aula 1 — ETL na prática: Tractian → dados limpos

## 1. O que é ETL?

ETL são 3 etapas:

- **Extract (Extrair):** pegar o dado onde ele está, sem mudar nada ainda.
- **Transform (Transformar):** limpar, padronizar e corrigir.
- **Load (Carregar):** salvar o resultado limpo num lugar confiável.

No seu trabalho hoje, você já faz ETL — só que manualmente, no Excel.
O pipeline faz a mesma coisa, mas com código, para repetir toda semana
sem erro e sem retrabalho.

## 2. Por que o arquivo original dá trabalho?

O export do Tractian vem assim:

- Codificação **UTF-16**, não UTF-8. Se abrir como UTF-8, vira caracteres estranhos.
- Separado por **TAB**, não por vírgula. Por isso a extensão é `.txt`.
- Horas em texto `HH:MM:SS`, tipo `07:00:00`. Para somar horas, precisamos
  converter para número decimal: `7.0`.
- Data em texto `DD/MM/AAAA`, tipo `07/11/2026`. Para filtrar por período,
  precisamos converter para data de verdade.
- Categoria com vários valores no mesmo campo, separados por vírgula.
  Ex: `Ajuste Técnico / Regulagem, Apoio à Produção`.
  Se contar assim, essa OS conta 1 vez para uma categoria só, e o total
  por categoria fica errado. Por isso criamos uma tabela explodida:
  uma linha por OS × categoria.
- Responsável `-` não é uma pessoa, é dado ausente. No pipeline, vira vazio.

## 3. O que o `pipeline.py` faz, linha a linha

- Lê tudo como texto (`dtype=str`) primeiro, para não perder informação
  antes de limpar.
- Valida as colunas obrigatórias — as mesmas que o seu dashboard exige:
  Ativo, Categoria, Status, Total de Horas Apontadas e Responsáveis.
- Converte ID para número e remove duplicatas por ID.
  ID é a chave da ordem de serviço: uma OS, um ID.
- Converte horas com a função `horas_para_decimal()`.
- Cria `categoria_principal` (a primeira da lista) e `n_categorias`.
- Conta os problemas encontrados e salva em `kpis.json`, na chave `validacao`.

## 4. Como conferir se deu certo?

Depois de rodar, compare com o que você já sabe do dashboard:

- Total de OS: **170**
- Concluídas: **136 (80,0%)**
- Horas estimadas: **339,63h**
- Horas apontadas: **303,9h**

Se esses 4 números baterem, o pipeline está lendo os mesmos dados que
você tratava manualmente. Se não bater, a gente investiga a diferença
juntos — isso também é engenharia de dados.

## 5. Exercício para você

1. Rode `python3 src/pipeline.py` e leia a saída no terminal.
2. Abra `data/processed/kpis.json` e confira os 4 números acima.
3. Abra `data/processed/os_limpo.csv` e procure uma OS com mais de
   uma categoria. Veja como ela aparece em `os_categorias.csv`.
4. Me diga: hoje, quando você trata manualmente, o que você faz com
   uma OS que tem 2 categorias? Conta nas duas, ou só na primeira?
   Essa resposta define a regra do próximo passo.
