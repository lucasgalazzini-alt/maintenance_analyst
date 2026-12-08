# Arquitetura — decisões, fluxo e limitações

## Fluxo

```
Tractian (export .txt)
  → src/pipeline.py (ETL)
    → os_limpo.csv + os_categorias.csv + kpis.json + manutencao.db
  → src/modelagem.py (modelo dimensional)
    → modelo.db: dim_ativo, dim_tecnico, dim_categoria, dim_tempo,
      fct_ordem_servico, ponte_os_categoria
  → tests/test_pipeline.py (validação)
  → Dashboard / SQL (consumo)
```

O dashboard HTML (PCM PRO v5.0) está em `dashboard/` e, desde a
v2.0, abre já carregando a amostra anonimizada de novembro (546 OS),
sem upload manual de `.xlsx`. O upload continua funcionando para
outros arquivos. As horas do período na amostra são 406 h (21 dias
úteis × 19h20, produção de segunda a sexta; no sábado só a
manutenção trabalha) e as OS sem ativo aparecem como "Sem ativo",
fora dos rankings de ativos críticos.

## Decisões

### 1. Por que ler UTF-16 e TAB explicitamente?
Porque é assim que o Tractian exporta. Ler como UTF-8/CSV quebra os
acentos e mistura as colunas. O pipeline diz `encoding="utf-16"` e
`sep="\t"` para não depender de adivinhação. Se o Tractian mudar o
formato, o pipeline falha com erro claro na validação de colunas —
isso é melhor do que gerar KPI errado em silêncio. Mas atenção:
isso só vale para mudança de *nome de coluna*. Se o Tractian mudar
o *formato de um valor* (por exemplo, a data), o pipeline NÃO falha:
a data vira silenciosamente dado ausente e aparece na validação
como `datas_ausentes` (a contagem cresce), sem erro nenhum. Foi
o que aconteceu na v1.1: o formato da data mudou e, sem a correção
para aceitar os dois formatos, as 429 datas válidas virariam ausentes.

Na v1.1 o Tractian mudou o formato da data: antes `DD/MM/AAAA`,
agora `AAAA-MM-DD HH:MM`. O pipeline aceita os dois formatos
(tenta o antigo primeiro e, para o que sobrar, o novo) e descarta
a hora. Sem essa correção, as 429 datas válidas da amostra nova
virariam ausentes (e a validação mostraria 429 datas ausentes a mais).

### 2. Por que ID é a chave?
ID é o único campo que identifica uma OS sem ambiguidade. Título,
ativo e data se repetem. Por isso: ID vira inteiro, duplicata por ID
é removida e a contagem de duplicatas entra na validação.

### 3. Por que categoria explodida?
Uma OS pode ter 2 ou 3 categorias no mesmo campo, separadas por
vírgula. Se contarmos só a primeira, as outras categorias ficam
subestimadas. Se contarmos a OS inteira em cada categoria, o total de
OS por categoria soma mais que 546. As duas contagens são válidas,
para perguntas diferentes — por isso existem duas tabelas:
- `os_limpo.csv`: 1 linha por OS, com `categoria_principal` (a primeira).
- `os_categorias.csv`: 1 linha por OS × categoria (646 linhas na amostra).

**Pergunta em aberto:** o David ainda não respondeu se, no trabalho
dele, uma OS com 2 categorias conta nas duas ou só na principal.
Enquanto não responder, as duas tabelas ficam disponíveis e o README
deixa a dúvida registrada. Não inventar a regra.

### 4. Por que SQLite nesta fase?
Porque não precisa instalar servidor, o arquivo `.db` vai junto com o
projeto e dá para treinar SQL de verdade (JOIN, GROUP BY). Para
produção, com vários usuários e carga semanal maior, o próximo passo
seria Postgres ou DuckDB + Parquet. Não complicar antes da hora.

### 5. Por que horas em decimal e não em HH:MM:SS?
Porque texto não soma. `07:30:00` precisa virar `7.5` para somar,
tirar média e comparar. A conversão é horas + minutos/60 +
segundos/3600, com 4 casas decimais no cálculo e 2 nos totais.

### 6. Por que Responsáveis vira vazio quando é "-"?
Porque `-` não é uma pessoa. Contar `-` como técnico inflaria a
equipe e distorceria horas por técnico. Dado ausente é dado ausente:
vira vazio e entra na contagem de `sem_responsavel` (36 na amostra).

### 6b. Por que "-" em horas vira 0,0 e ainda é contado?
Na amostra nova, 373 OS não têm horas estimadas e 96 não têm horas
apontadas — o campo vem como `-`, não como `00:00:00`. O pipeline
converte `-` para 0,0 (para o total somar), mas registra a ausência
em `sem_horas_estimadas` e `sem_horas_apontadas` no `kpis.json`.
Assim o total de 357,02 h estimadas não esconde que só 173 OS
tinham o valor preenchido. Zero de verdade e dado ausente são
coisas diferentes, e a validação mostra a diferença.

### 7. Por que a amostra anonimizada mantém os números?
Porque o objetivo da amostra é provar que o pipeline funciona.
Se mudássemos horas ou datas, os KPIs não bateriam mais com o real
e a amostra perderia o valor. Só nomes foram trocados, por códigos
consistentes em ordem alfabética (na v1.1; na v1.0 era por frequência).

### 8. Por que tecnico_id é o primeiro responsável?
Simplificação consciente da v1: a fct tem uma coluna `tecnico_id`,
e uma OS pode ter vários técnicos. Para não duplicar a OS na fct,
atribuímos o primeiro nome da lista. As horas dessa OS vão inteiras
para ele nessa consulta. A divisão correta de horas por técnico
(ponte OS × técnico, com rateio ou sem rateio) é um próximo passo
e está registrada como limitação, não escondida.

## Limitações conhecidas

1. **MTBF, MTTR e disponibilidade não são calculados aqui ainda.**
   Eles dependem de "horas do período" (406 h na amostra de
   novembro, na v2.0 — era 95 h na amostra de 1 a 7 de novembro) e
   da regra "só paradas emergenciais contam para disponibilidade".
   Esses dois parâmetros são digitados na tela e não estão no arquivo.
2. **Horas por técnico são aproximadas** (ver decisão 8) — e o
   dashboard conta diferente do pipeline. O pipeline e a modelagem
   dão as horas inteiras da OS ao PRIMEIRO responsável (`tecnico_id`
   na fct). O dashboard dá as horas inteiras a CADA técnico listado
   na OS. Por isso a soma das horas por técnico no dashboard é
   1313,08h, 28% acima das 1025,79h reais apontadas — a mesma hora
   é contada mais de uma vez quando a OS tem mais de um técnico.
   Exemplos na amostra: Tecnico_04 tem 70,00h no pipeline (47 OS
   como primeiro responsável) e 152,58h no dashboard (73 OS em
   qualquer posição); Tecnico_08 tem 50,07h no pipeline e 108,07h
   no dashboard. O Tecnico_02 coincide nos dois (172,07h / 105 OS)
   porque ele é sempre o primeiro responsável quando aparece.
   Já o `kpis.json` (`os_por_responsavel`) conta por técnico — uma
   OS com 2 técnicos conta 1 vez para cada um — e não é a mesma
   contagem do `tecnico_id` da fct. A divisão correta de horas por
   técnico (ponte OS × técnico) continua sendo um próximo passo.
3. **Sem orquestração:** o pipeline roda manualmente. Não há
   agendamento nem log de execução versionado.
4. **Sem teste de schema do dashboard:** o pipeline valida as colunas
   que ele precisa, mas não garante que o `.xlsx` gerado depois terá
   exatamente o formato que o dashboard espera.
5. **Dados de um único período** (novembro de 2026, 546 OS).
   Comparativo de períodos depende de salvar cada mês separado —
   o modelo já prevê isso com `dim_tempo`, mas ainda não há rotina
   de acúmulo mensal. Atenção: os vencimentos válidos vão de
   27/10/2026 a 30/12/2026 e 117 OS não têm vencimento — "novembro"
   é o mês do export, não um filtro exato por data de vencimento.
6. **140 OS sem ativo informado** (`-` no campo Ativo). O pipeline
   não inventa ativo: `-` vira uma linha de `dim_ativo` com 140 OS.
   O maior ativo de verdade é o Túnel de Congelamento Hambúrguer
   (43 OS).

### Observação: 5 títulos contêm quebra de linha
Cinco OS (IDs 48105, 48002, 48413, 48414 e 48415) têm o título com
quebra de linha dentro de aspas no arquivo bruto. Por isso o arquivo
não pode ser lido com split de linhas: é preciso usar o módulo
`csv` com `delimiter="\t"`, que respeita as aspas. O pandas já faz
isso. O teste 6b cobre esse caso.

### O que mudou na v2.0 (dashboard, novembro, 546 OS)

- O dashboard (PCM PRO v5.0) foi publicado em `dashboard/` e abre
  já com a amostra de 546 OS, sem upload. É a mesma amostra da v1.1
  — nada foi duplicado: os 170 OS da v1.0 não estão mais na árvore
  atual, só como referência histórica.
- Horas do período: 406 h (21 dias úteis × 19h20; produção de
  segunda a sexta, sábado só manutenção). Com 95 h, a utilização
  do Tecnico_02 passava de 100% (181,1%); com 406 h fica 42,4%.
- As 140 OS sem ativo aparecem como "Sem ativo", fora dos rankings
  de ativos críticos, mas contadas nos totais.
- O dashboard está publicado no GitHub Pages em
  https://lucasgalazzini-alt.github.io/maintenance_analyst/dashboard/

### O que mudou na v1.1 (novembro inteiro, 546 OS)

- A amostra passou de 1 a 7 de novembro (170 OS) para o export de
  novembro inteiro (546 OS). O export novo não é um superconjunto
  da amostra antiga: 8 OS da v1.0 não estão mais nele.
- O formato da data mudou (`DD/MM/AAAA` → `AAAA-MM-DD HH:MM`) e o
  pipeline passou a aceitar os dois formatos.
- Corrigido um erro que a v1.0 nunca tinha encontrado: com datas
  ausentes, `min()`/`max()` da coluna de datas quebrava (mistura
  data com vazio). Agora o período usa só as datas válidas.
- A versão de estudo (`pipeline_estudo.py`) quebrava com horas
  `-` (o `int("-")` não tinha tratamento). Agora `-` vira 0,0,
  igual à versão de produção.
- A anonimização passou de ordem por frequência para ordem
  alfabética, para o código não depender do tamanho da amostra.
