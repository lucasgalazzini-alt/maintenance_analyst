# Aula 2 — Modelagem dimensional, linha por linha

Arquivo para estudar: `src/modelagem.py`
Para rodar: `python3 src/modelagem.py`
Exemplos com a amostra anonimizada (`Tecnico_01`, etc.).

## 1. O que é modelagem dimensional? (simples)

Imagine uma planilha gigante com tudo misturado: OS, ativo, técnico,
categoria e data na mesma tabela. Funciona, mas repete informação e
fica fácil errar.

Modelagem dimensional separa em dois tipos de tabela:

- **dim (dimensão):** o "quem / o quê / quando". Descreve as coisas.
  Ex: `dim_ativo` (as máquinas), `dim_tecnico` (as pessoas).
  Uma linha por coisa. Não tem número para somar.
- **fct (fato):** o "o que aconteceu". Os eventos e os números.
  Ex: `fct_ordem_servico` (as OS). Uma linha por OS, com horas
  estimadas e apontadas para somar.

É como organizar uma oficina: ferramentas numa caixa, peças noutra,
e uma ficha dizendo qual ferramenta foi usada em qual peça.

## 2. Chave primária e chave estrangeira (simples)

- **Chave primária (PK):** o número que identifica a linha, sem repetir.
  Na `fct_ordem_servico`, a PK é o `id` — o próprio ID do Tractian.
  Na `dim_ativo`, a PK é o `id` que o script cria (1, 2, 3...).
- **Chave estrangeira (FK):** um campo na fct que aponta para a PK
  de uma dim. Ex: `ativo_id = 33` na fct significa "o ativo de id 33
  na dim_ativo", que é a Envelopadora 01 - Ilapak.

O `JOIN` no SQL é só seguir essa seta: junta a fct com a dim pelo id.

## 3. As 5 tabelas (com exemplos reais da amostra)

### dim_ativo — 69 linhas
Uma linha por ativo. Colunas: `id`, `ativo`, `local`.
Exemplo: `id 33 | Envelopadora 01 - Ilapak | Embalagem Primária`
(12 OS na amostra — o ativo com mais OS).
Outro: `id 69 | Túnel de Congelamento Hambúrguer | Manipulação`
(11 OS).
O `local` é o mais comum daquele ativo, porque um ativo quase
sempre fica no mesmo lugar.

### dim_tecnico — 18 linhas
Uma linha por técnico. Colunas: `id`, `tecnico`.
Exemplo: `id 1 | Tecnico_01`, `id 2 | Tecnico_02`.
O código vem da frequência: `Tecnico_01` é o nome que mais aparece
como responsável individual (28 ocorrências, contando OS com mais
de um responsável).
Atenção: são 18 códigos porque o campo Responsáveis tem 18 nomes
diferentes — incluindo 2 rótulos de equipe, que receberam código
igual aos demais para não vazar o nome da equipe.

### dim_categoria — 17 linhas
Uma linha por categoria. Colunas: `id`, `categoria`.
Exemplo: `Preventiva Elétrica`, `Ajuste Técnico / Regulagem`,
`Emergencial Elétrica`. São 17 categorias distintas na amostra.

### dim_tempo — 6 linhas
Uma linha por dia. Colunas: `id`, `data`, `ano`, `mes`, `dia`.
Exemplo: `id 1 | 2026-11-02 | 2026 | 11 | 2`.
São 6 dias porque a amostra vai de 02 a 07 de novembro (não há OS
com vencimento em 01/11). Ano, mês e dia separados facilitam
filtrar "todas as OS de novembro" no dashboard.

### fct_ordem_servico — 170 linhas
Uma linha por OS. Colunas:
`id`, `titulo`, `status`, `ativo_id`, `local`, `tecnico_id`,
`categoria_principal`, `n_categorias`, `data_id`,
`data_vencimento`, `horas_estimadas`, `horas_apontadas`.

Exemplo real (OS 48157, amostra):
`id 48157 | Concluída | ativo_id 69 | tecnico_id 13 | 7.0h apontadas`
Lendo: a OS 48157 foi no Túnel de Congelamento Hambúrguer
(id 69 na dim_ativo), feita pelo Tecnico_13, concluída, 7h apontadas.

## 4. A tabela ponte — ponte_os_categoria (188 linhas)

Uma OS pode ter várias categorias. Uma categoria tem várias OS.
Isso se chama relação muitos-para-muitos, e não cabe numa coluna só.

A solução é a tabela ponte: uma linha por OS × categoria.
Colunas: `os_id`, `categoria_id`.

Na amostra: 170 OS viram 188 linhas — 18 OS têm mais de uma categoria.
Por isso o total por categoria na ponte soma 188, não 170.

## 5. Como o modelagem.py transforma o CSV nas tabelas

Linha por linha, em resumo (o código tem comentário em cada parte):

1. Lê `os_limpo.csv` (170 linhas).
2. `dim_ativo`: agrupa por Ativo (`groupby`) e pega o Local mais
   comum. Cria `id` de 1 a 69.
3. `dim_tecnico`: quebra Responsáveis por vírgula, junta todos os
   nomes, tira repetidos, ordena e cria `id` de 1 a 18.
4. `dim_categoria`: mesmo processo com Categoria — 17 linhas.
5. `dim_tempo`: pega as datas únicas, ordena e cria `id` de 1 a 6,
   com ano, mês e dia separados.
6. Cria os mapas nome → id (dicionários). Ex: `{"Envelopadora 01…": 33}`.
7. Monta a `fct`: para cada OS, troca o nome do ativo pelo `ativo_id`,
   o nome do técnico pelo `tecnico_id` e a data pelo `data_id`.
8. `tecnico_id` usa o **primeiro** responsável da lista. É uma
   simplificação da v1 (ver limitações): as horas da OS vão inteiras
   para ele nas consultas por técnico.
9. `tecnico_id` usa tipo `Int64` (com I maiúsculo): inteiro que aceita
   vazio. Sem isso, as 6 OS sem responsável fariam a coluna virar
   decimal (`13.0` em vez de `13`).
10. Salva tudo no SQLite (`modelo.db`) e roda as 3 consultas de exemplo.

## 6. As 3 consultas de exemplo (e as respostas na amostra)

**1) Top 10 ativos por número de OS**
Junta fct com dim_ativo, agrupa por ativo e ordena.
Resposta: Envelopadora 01 - Ilapak (12), Túnel de Congelamento
Hambúrguer (11), Envelopadora 05 - Ilapak (9).

**2) Horas apontadas por técnico**
Junta fct com dim_tecnico, soma `horas_apontadas` por técnico.
Resposta (top 3): Tecnico_01 (28 OS, 48,25h), Tecnico_05 (14 OS,
45,33h), Tecnico_07 (12 OS, 37,93h).
Lembrete: horas atribuídas ao primeiro responsável (ver item 8 acima).

**3) OS por status**
Agrupa a fct por status e calcula a porcentagem.
Resposta: Concluída 136 (80,0%), Em Aberto 31 (18,2%),
Em Espera 2 (1,2%), Em Progresso 1 (0,6%).

## 7. Limitações (não esconder)

- `tecnico_id` é o primeiro responsável: horas por técnico são
  aproximadas quando a OS tem mais de um técnico.
- O modelo ainda não calcula MTBF, MTTR e disponibilidade — eles
  precisam das horas do período (95 h no dashboard) e da regra
  "só emergencial conta", que não estão no arquivo.
- `dim_ativo.local` é o local mais comum, não uma regra de negócio:
  se um ativo mudar de setor, o histórico fica com o local novo.

## 8. Exercício

No SQLite, responda sem olhar as respostas acima:
1. Qual ativo tem mais OS?
2. Quantas horas o Tecnico_01 apontou?
3. Quantas OS cada status tem?

Depois faça uma pergunta sua em SQL, por exemplo: horas apontadas
por local. Compare com o `kpis.json` e veja se bate.
