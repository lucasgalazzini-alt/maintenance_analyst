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
  de uma dim. Ex: `ativo_id = 41` na fct significa "o ativo de id 41
  na dim_ativo", que é a Envelopadora 01 - Ilapak.

O `JOIN` no SQL é só seguir essa seta: junta a fct com a dim pelo id.

## 3. As 6 tabelas (com exemplos reais da amostra)

São 6 tabelas no total: as 5 abaixo mais a tabela ponte
`ponte_os_categoria`, explicada na seção 4.

### dim_ativo — 91 linhas
Uma linha por ativo. Colunas: `id`, `ativo`, `local`.
Exemplo: `id 91 | Túnel de Congelamento Hambúrguer | Manipulação`
(43 OS na amostra — o maior ativo de verdade).
Outro: `id 41 | Envelopadora 01 - Ilapak | Embalagem Primária`
(20 OS).
Atenção: `id 1 | - | Embalagem Primária` tem 140 OS. `-` é o ativo não
informado no Tractian — o pipeline não inventa ativo, e `-` vira
uma linha da dim como qualquer outro valor. Por isso o "top 1" das
consultas é `-`, e o top de verdade começa no Túnel.
O `local` é o mais comum daquele ativo, porque um ativo quase
sempre fica no mesmo lugar. No caso do `-`, há um empate triplo
(20 OS em "Embalagem Primária", 20 em "Embalagem Primária e
Secundária" e 20 em "Manipulação, Embalagem Primária e Secundária"),
e o valor guardado é o primeiro em ordem alfabética — ou seja, é
arbitrário, não é uma regra de negócio.

### dim_tecnico — 20 linhas
Uma linha por técnico. Colunas: `id`, `tecnico`.
Exemplo: `id 1 | Tecnico_01`, `id 2 | Tecnico_02`.
O código vem da ordem alfabética dos nomes (na v1.1; na v1.0 era
por frequência). `Tecnico_02` é o nome que mais aparece como
responsável: 105 OS como primeiro responsável — e também 105 em
qualquer posição, porque ele é sempre o primeiro quando aparece.
Cuidado com as três contagens, que são diferentes: 88 é quantas OS
têm `Responsáveis` igual a só "Tecnico_02" (ele sozinho); 105 é
quantas têm ele como primeiro responsável; 105 é quantas têm ele
em qualquer posição. No `kpis.json`, `os_por_responsavel` conta
por técnico (qualquer posição); na fct, `tecnico_id` é só o primeiro.
Atenção: são 20 códigos porque o campo Responsáveis tem 20 nomes
diferentes — incluindo 2 rótulos de equipe, que receberam código
igual aos demais para não vazar o nome da equipe.

### dim_categoria — 22 linhas
Uma linha por categoria. Colunas: `id`, `categoria`.
Exemplo: `Preventiva Elétrica`, `Ajuste Técnico / Regulagem`,
`Emergencial Elétrica`. São 22 categorias distintas na amostra.

### dim_tempo — 33 linhas
Uma linha por dia. Colunas: `id`, `data`, `ano`, `mes`, `dia`.
Exemplo: `id 1 | 2026-10-27 | 2026 | 10 | 27`.
São 33 dias porque os vencimentos válidos vão de 27/10/2026 a
30/12/2026. As 117 OS sem vencimento (`-`) não aparecem aqui,
porque não têm data. Ano, mês e dia separados facilitam
filtrar "todas as OS de novembro" no dashboard.

### fct_ordem_servico — 546 linhas
Uma linha por OS. Colunas:
`id`, `titulo`, `status`, `ativo_id`, `local`, `tecnico_id`,
`categoria_principal`, `n_categorias`, `data_id`,
`data_vencimento`, `horas_estimadas`, `horas_apontadas`.

Exemplo real (OS 48157, amostra):
`id 48157 | Concluída | ativo_id 91 | tecnico_id 12 | 7.0h apontadas`
Lendo: a OS 48157 foi no Túnel de Congelamento Hambúrguer
(id 91 na dim_ativo), feita pelo Tecnico_12, concluída, 7h apontadas.

## 4. A tabela ponte — ponte_os_categoria (646 linhas)

Uma OS pode ter várias categorias. Uma categoria tem várias OS.
Isso se chama relação muitos-para-muitos, e não cabe numa coluna só.

A solução é a tabela ponte: uma linha por OS × categoria.
Colunas: `os_id`, `categoria_id`.

Na amostra: 546 OS viram 646 linhas — 99 OS têm mais de uma categoria
(98 com 2 e 1 com 3).
Por isso o total por categoria na ponte soma 646, não 546.

## 5. Como o modelagem.py transforma o CSV nas tabelas

Linha por linha, em resumo (o código tem comentário em cada parte):

1. Lê `os_limpo.csv` (546 linhas).
2. `dim_ativo`: agrupa por Ativo (`groupby`) e pega o Local mais
   comum. Cria `id` de 1 a 91.
3. `dim_tecnico`: quebra Responsáveis por vírgula, junta todos os
   nomes, tira repetidos, ordena e cria `id` de 1 a 20.
4. `dim_categoria`: mesmo processo com Categoria — 22 linhas.
5. `dim_tempo`: pega as datas únicas, ordena e cria `id` de 1 a 33,
   com ano, mês e dia separados.
6. Cria os mapas nome → id (dicionários). Ex: `{"Envelopadora 01…": 41}`.
7. Monta a `fct`: para cada OS, troca o nome do ativo pelo `ativo_id`,
   o nome do técnico pelo `tecnico_id` e a data pelo `data_id`.
8. `tecnico_id` usa o **primeiro** responsável da lista. É uma
   simplificação da v1 (ver limitações): as horas da OS vão inteiras
   para ele nas consultas por técnico.
9. `tecnico_id` usa tipo `Int64` (com I maiúsculo): inteiro que aceita
   vazio. Sem isso, as 36 OS sem responsável fariam a coluna virar
   decimal (`13.0` em vez de `13`).
10. Salva tudo no SQLite (`modelo.db`) e roda as 3 consultas de exemplo.
## 6. As 3 consultas de exemplo (e as respostas na amostra)

**1) Top 10 ativos por número de OS**
Junta fct com dim_ativo, agrupa por ativo e ordena.
Resposta: `-` (140, sem ativo informado), Túnel de Congelamento
Hambúrguer (43), Encartuchadora 04 (24).

**2) Horas apontadas por técnico**
Junta fct com dim_tecnico, soma `horas_apontadas` por técnico.
Resposta (top 3): Tecnico_02 (105 OS, 172,07h), Tecnico_14 (58 OS,
156,61h), Tecnico_07 (60 OS, 142,03h).
Lembrete: horas atribuídas ao primeiro responsável (ver item 8 acima).
E o Tecnico_01, que a Aula 2 pergunta no exercício: 6 OS, 5,5h
(como primeiro responsável).

**3) OS por status**
Agrupa a fct por status e calcula a porcentagem.
Resposta: Concluída 446 (81,7%), Em Aberto 93 (17,0%),
Em Espera 2 (0,4%), Em Progresso 5 (0,9%).

## 7. Limitações (não esconder)

- `tecnico_id` é o primeiro responsável: horas por técnico são
  aproximadas quando a OS tem mais de um técnico.
- O modelo ainda não calcula MTBF, MTTR e disponibilidade — eles
  precisam das horas do período (406 h no dashboard) e da regra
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
