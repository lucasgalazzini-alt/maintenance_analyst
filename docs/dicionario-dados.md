# Dicionário de dados — Tractian → os_limpo.csv

Fonte: export do Tractian, arquivo `.txt`, UTF-16, separado por TAB.
Período da amostra: novembro de 2026 (export `NOVEMBRO.csv`).
546 linhas, 1 por OS. Vencimentos válidos de 27/10/2026 a
30/12/2026 (419 em novembro, 5 em outubro, 5 em dezembro);
117 OS sem vencimento (`-`).

Exemplos abaixo usam a amostra anonimizada (`Tecnico_01`, etc.).
Nomes reais não aparecem neste documento.

## Tabela original (como vem do Tractian)

| Coluna | Tipo original | Exemplo | Regra de limpeza |
|---|---|---|---|
| ID | texto (número) | `48157` | Vira inteiro. É a chave da OS. Remove duplicata por ID. |
| Título | texto | `Degelo do Túnel de Congelamento de Hambúrguer e Almondega` | Tira espaços do começo e do fim. Mantém o texto original. |
| Status | texto | `Concluída` | Valores vistos: Concluída, Em Aberto, Em Espera, Em Progresso. Não traduzir nem padronizar além do trim. |
| Ativo | texto | `Túnel de Congelamento Hambúrguer` | Tira espaços. Mantém o nome como está no Tractian. |
| Local | texto | `Embalagem Primária` | Tira espaços. Atenção: pode conter vírgula (`Manipulação, Embalagem Primária e Secundária`) — é um valor só, não separar. |
| Responsáveis | texto | `Tecnico_01` ou `Tecnico_02, Tecnico_03` | Pode ter vários nomes separados por vírgula. `-` vira vazio (dado ausente). Na amostra, nomes viram `Tecnico_01`…`Tecnico_20` (ordem alfabética). |
| Categoria | texto | `Preventiva Elétrica` ou `Ajuste Técnico / Regulagem, Apoio à Produção` | Pode ter várias, separadas por vírgula. Guardar a lista completa e a primeira como `categoria_principal`. |
| Data de Vencimento | texto `DD/MM/AAAA` ou `AAAA-MM-DD HH:MM` | `07/11/2026` ou `2026-11-30 23:59` | Vira data (`2026-11-07`). A hora é descartada. `-` vira vazio e entra na validação (117 na amostra). |
| Total de Horas Estimadas | texto `HH:MM:SS` ou `-` | `07:00:00` | Vira decimal: `7.0`. Fórmula: horas + minutos/60 + segundos/3600. `-` vira `0.0` e entra na validação como hora ausente (373 na amostra). |
| Total de Horas Apontadas | texto `HH:MM:SS` ou `-` | `00:25:00` | Vira decimal: `0.4167` (arredondado para 4 casas no cálculo, 2 casas nos totais). `-` vira `0.0` e entra na validação como hora ausente (96 na amostra). |

## Colunas criadas pelo pipeline (em os_limpo.csv)

| Coluna | Tipo | Exemplo | Regra |
|---|---|---|---|
| data_vencimento | data (`AAAA-MM-DD`) | `2026-11-07` | Data convertida de Data de Vencimento. |
| horas_estimadas | decimal | `7.0` | Horas estimadas em decimal. |
| horas_apontadas | decimal | `0.4167` | Horas apontadas em decimal. |
| categoria_principal | texto | `Preventiva Elétrica` | Primeiro item da lista de categorias. |
| n_categorias | inteiro | `2` | Quantos itens tem a lista de categorias. |

## Tabela os_categorias.csv (explodida)

Uma linha por OS × categoria. Serve para contar categoria sem errar.

| Coluna | Tipo | Exemplo |
|---|---|---|
| ID | inteiro | `47973` |
| categoria | texto | `Apoio à Produção` |

Na amostra: 546 OS viram 646 linhas — 99 OS têm mais de uma categoria
(98 com 2 e 1 com 3).

## Regras de validação (o pipeline conta e registra em kpis.json)

| Checagem | Amostra |
|---|---|
| Linhas lidas | 546 |
| IDs duplicados removidos | 0 |
| Datas ausentes (OS sem vencimento, `-`) | 117 |
| Sem responsável | 36 |
| Sem categoria | 0 |
| Sem horas estimadas (`-`) | 373 |
| Sem horas apontadas (`-`) | 96 |
| Horas negativas | 0 |

## Valores que o dashboard usa como entrada manual

Não estão no arquivo do Tractian e não entram neste pipeline (ainda):

| Item | Valor padrão no dashboard | Observação |
|---|---|---|
| Horas do período | 406 h | Digitado na tela; base para MTBF/MTTR/disponibilidade. 21 dias úteis de novembro × 19h20 (05:00–00:20). |
| Meta de disponibilidade | 95% | Digitada na tela. |

Documentar esses dois valores é um próximo passo: sem eles, MTBF e
disponibilidade não são reproduzíveis só com o arquivo.
