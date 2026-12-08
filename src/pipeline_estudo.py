# ============================================================
# PIPELINE DE ESTUDO — Manutenção / Tractian
# Objetivo: você entender cada linha, sem pressa.
# Como rodar:  python3 src/pipeline_estudo.py
# ============================================================
# Ideia geral:
#   Tractian (arquivo .txt)  ->  Python limpa  ->  CSV + KPIs limpos
# Isso é ETL: Extract (pegar), Transform (limpar), Load (salvar).
# ============================================================

# Passo 1: importa a biblioteca pandas.
# pandas é a ferramenta do Python para trabalhar com tabelas.
# Pense nela como um Excel programável.
import pandas as pd

# Passo 2: importa json.
# json serve para salvar os KPIs num arquivo de texto organizado.
import json

# Passo 3: importa Path.
# Path ajuda a montar caminhos de pastas sem errar barra / ou \.
from pathlib import Path

# Passo 4: define onde está a raiz do projeto.
# __file__ é este arquivo. .parent sobe uma pasta (src -> projeto).
# .resolve() transforma em caminho completo.
PASTA_PROJETO = Path(__file__).resolve().parent.parent

# Passo 5: define o arquivo de entrada.
# É o export original do Tractian, que você já baixou.
# Nesta versão publicável, a entrada padrão é a amostra anonimizada.
ARQUIVO_ENTRADA = PASTA_PROJETO / "data" / "sample" / "raw_amostra_anonimizada.txt"

# Passo 6: define a pasta de saída.
# Tudo que o pipeline criar vai para data/processed_estudo/.
# É uma pasta SEPARADA da produção (data/processed/) de propósito:
# o kpis.json da versão de estudo é menor (6 chaves, sem a validação)
# e, se fosse para a mesma pasta, ele apagaria o kpis.json completo
# da produção. Assim os dois convivem sem se sobrescrever.
PASTA_SAIDA = PASTA_PROJETO / "data" / "processed_estudo"

# Passo 7: cria a pasta de saída se ela não existir.
# exist_ok=True significa: se já existir, não dá erro.
PASTA_SAIDA.mkdir(parents=True, exist_ok=True)

# Passo 8: lista das colunas que não podem faltar.
# São as mesmas colunas que o seu dashboard exige.
COLUNAS_OBRIGATORIAS = [
    "ID",
    "Título",
    "Status",
    "Ativo",
    "Local",
    "Responsáveis",
    "Categoria",
    "Data de Vencimento",
    "Total de Horas Estimadas",
    "Total de Horas Apontadas",
]

# ============================================================
# ETAPA 1 — EXTRACT (Extrair): ler o arquivo original
# ============================================================

# Passo 9: mostra no terminal o que está acontecendo.
print("[1/4] Lendo o arquivo do Tractian...")

# Passo 10: lê o arquivo e guarda numa tabela chamada df.
# df = DataFrame, ou seja, uma tabela do pandas.
# sep="\t" = as colunas são separadas por TAB, não por vírgula.
# encoding="utf-16" = o arquivo foi salvo nesse formato pelo Tractian.
# dtype=str = lê tudo como texto primeiro, para não quebrar nada.
# keep_default_na=False = não transforma texto vazio em NaN sozinho.
df = pd.read_csv(
    ARQUIVO_ENTRADA,
    sep="\t",
    encoding="utf-16",
    dtype=str,
    keep_default_na=False,
)

# Passo 11: limpa o nome das colunas.
# lstrip remove um caractere invisível (BOM) que pode vir no início.
# strip remove espaço no começo e no fim.
df.columns = [c.lstrip("\ufeff").strip() for c in df.columns]

# Passo 12: mostra quantas linhas e colunas foram lidas.
# len(df) = número de linhas. Aqui deve dar 546.
print(f"  Linhas lidas: {len(df)}")

# Passo 13: verifica se falta alguma coluna obrigatória.
# Para cada coluna da lista, verifica se ela está em df.columns.
# O resultado vai para a variável 'faltando'.
faltando = [c for c in COLUNAS_OBRIGATORIAS if c not in df.columns]

# Passo 14: se faltar alguma coluna, para tudo com erro.
# É melhor parar agora do que gerar KPI errado depois.
if faltando:
    raise SystemExit(f"ERRO: faltam colunas: {faltando}")

# Passo 15: confirma que as colunas estão certas.
print("  Colunas obrigatórias: OK")

# ============================================================
# ETAPA 2 — TRANSFORM (Transformar): limpar os dados
# ============================================================

print("[2/4] Limpando os dados...")

# Passo 16: transforma a coluna ID em número.
# errors="coerce" = se não for número, vira vazio em vez de quebrar.
df["ID"] = pd.to_numeric(df["ID"], errors="coerce")

# Passo 17: remove linhas sem ID.
# Sem ID não dá para saber qual OS é. dropna = joga fora o vazio.
df = df.dropna(subset=["ID"])

# Passo 18: transforma ID em número inteiro.
# astype(int) = muda o tipo para inteiro.
df["ID"] = df["ID"].astype(int)

# Passo 19: remove OS duplicada, mantendo a primeira.
# drop_duplicates = tira repetido. subset=["ID"] = compara só o ID.
# keep="first" = fica com a primeira ocorrência.
df = df.drop_duplicates(subset=["ID"], keep="first")

# Passo 20: limpa os textos.
# Para cada coluna de texto, tira espaço do começo e do fim.
# str.strip() é o mesmo que você faz no Excel com ARRUMAR().
for coluna in ["Título", "Status", "Ativo", "Local", "Responsáveis", "Categoria"]:
    df[coluna] = df[coluna].str.strip()

# Passo 21: trata o responsável "-".
# "-" não é uma pessoa, é dado ausente.
# Então trocamos "-" por texto vazio "".
df.loc[df["Responsáveis"] == "-", "Responsáveis"] = ""

# Passo 22: converte a data de texto para data de verdade.
# O Tractian mudou o formato no export de novembro: antes era
# dia/mês/ano, como "07/11/2026"; agora vem ano-mês-dia com hora,
# como "2026-11-30 23:59". Por isso tentamos o formato antigo
# primeiro e, para o que sobrar (exceto "-"), o formato novo.
# format="%d/%m/%Y" = dia/mês/ano. errors="coerce" = data inválida
# vira vazio, não quebra o código. .dt.date = fica só a data, sem hora.
datas = pd.to_datetime(
    df["Data de Vencimento"], format="%d/%m/%Y", errors="coerce"
)
sem_formato_antigo = datas.isna() & ~df["Data de Vencimento"].str.strip().isin(["-", ""])
datas.loc[sem_formato_antigo] = pd.to_datetime(
    df.loc[sem_formato_antigo, "Data de Vencimento"],
    format="%Y-%m-%d %H:%M", errors="coerce",
)
df["data_vencimento"] = datas.dt.date

# Passo 23: função para converter horas.
# Ela recebe um texto tipo "07:30:00" e devolve 7.5.
# def = define uma função. O nome dela é horas_para_decimal.
def horas_para_decimal(texto):
    # Se estiver vazio ou for "-" (hora ausente no Tractian), devolve 0.0.
    # Na amostra nova, 373 OS não têm horas estimadas ("-") e 96 não
    # têm horas apontadas — sem este tratamento o int("-") quebraria.
    if texto is None or str(texto).strip() in ("", "-"):
        return 0.0
    # Separa por ":" -> ["07", "30", "00"].
    partes = str(texto).strip().split(":")
    # Pega horas, minutos e segundos. Se faltar, usa 0.
    # Se o texto não for hora válida, devolve 0.0 em vez de quebrar.
    try:
        horas = int(partes[0])
        minutos = int(partes[1]) if len(partes) > 1 else 0
        segundos = int(partes[2]) if len(partes) > 2 else 0
    except ValueError:
        return 0.0
    # Converte tudo para horas: minutos / 60, segundos / 3600.
    return round(horas + minutos / 60 + segundos / 3600, 4)

# Passo 24: aplica a função na coluna de horas estimadas.
# .map() = aplica a função em cada linha da coluna.
df["horas_estimadas"] = df["Total de Horas Estimadas"].map(horas_para_decimal)

# Passo 25: aplica a mesma função nas horas apontadas.
df["horas_apontadas"] = df["Total de Horas Apontadas"].map(horas_para_decimal)

# Passo 26: separa as categorias.
# Uma OS pode ter "Ajuste, Apoio". split(",") quebra pela vírgula.
# O resultado é uma lista, tipo ["Ajuste", "Apoio"].
df["categorias_lista"] = df["Categoria"].map(
    lambda c: [x.strip() for x in str(c).split(",") if x.strip()]
)

# Passo 27: pega só a primeira categoria da lista.
# É a categoria principal, para contar cada OS uma vez.
df["categoria_principal"] = df["categorias_lista"].map(
    lambda lista: lista[0] if lista else ""
)

# Passo 28: conta quantas categorias cada OS tem.
# len() = tamanho da lista. Se tem 2, a OS aparece em 2 categorias.
df["n_categorias"] = df["categorias_lista"].map(len)

# ============================================================
# ETAPA 3 — KPIs: calcular a partir dos dados limpos
# ============================================================

print("[3/4] Calculando os KPIs...")

# Passo 29: total de OS.
# len(df) = número de linhas da tabela limpa.
total_os = len(df)

# Passo 30: quantas estão concluídas.
# df["Status"] == "Concluída" = True/False por linha.
# .sum() soma os True, ou seja, conta as concluídas.
concluidas = int((df["Status"] == "Concluída").sum())

# Passo 31: taxa de conclusão em %.
# concluidas / total * 100. round(..., 1) = 1 casa decimal.
taxa_conclusao = round(concluidas / total_os * 100, 1) if total_os else 0

# Passo 32: soma das horas estimadas.
# .sum() soma a coluna inteira. round(..., 2) = 2 casas decimais.
horas_estimadas_total = round(float(df["horas_estimadas"].sum()), 2)

# Passo 33: soma das horas apontadas.
horas_apontadas_total = round(float(df["horas_apontadas"].sum()), 2)

# Passo 34: mostra os 4 números principais no terminal.
# É a conferência: tem que dar 546, 446, 357.02 e 1025.79.
print(f"  Total OS: {total_os}")
print(f"  Concluídas: {concluidas} ({taxa_conclusao}%)")
print(f"  Horas estimadas: {horas_estimadas_total}h")
print(f"  Horas apontadas: {horas_apontadas_total}h")

# Passo 35: monta um dicionário com os KPIs.
# Dicionário é um conjunto de chave: valor, tipo {"total": 546}.
kpis = {
    "total_os": total_os,
    "concluidas": concluidas,
    "taxa_conclusao_pct": taxa_conclusao,
    "horas_estimadas_total": horas_estimadas_total,
    "horas_apontadas_total": horas_apontadas_total,
    "status": df["Status"].value_counts().to_dict(),
}

# ============================================================
# ETAPA 4 — LOAD (Carregar): salvar o resultado limpo
# ============================================================

print("[4/4] Salvando os dados limpos...")

# Passo 36: escolhe as colunas que vão para o CSV final.
# É a tabela limpa, uma linha por OS.
colunas_saida = [
    "ID",
    "Título",
    "Status",
    "Ativo",
    "Local",
    "Responsáveis",
    "Categoria",
    "categoria_principal",
    "n_categorias",
    "data_vencimento",
    "horas_estimadas",
    "horas_apontadas",
]

# Passo 37: cria a tabela final, ordenada por ID.
# sort_values("ID") = ordena do menor ID para o maior.
df_limpo = df[colunas_saida].sort_values("ID")

# Passo 38: salva a tabela limpa em CSV, em UTF-8.
# index=False = não salva o número da linha do pandas.
# encoding="utf-8" = formato padrão, que abre em qualquer lugar.
df_limpo.to_csv(PASTA_SAIDA / "os_limpo.csv", index=False, encoding="utf-8")

# Passo 39: cria a tabela de categorias explodida.
# explode() = uma linha que tinha 2 categorias vira 2 linhas.
# Serve para contar categoria sem errar o total.
df_categorias = df[["ID", "categorias_lista"]].explode("categorias_lista")
df_categorias = df_categorias.rename(columns={"categorias_lista": "categoria"})

# Passo 40: salva a tabela de categorias em CSV.
df_categorias.to_csv(PASTA_SAIDA / "os_categorias.csv", index=False, encoding="utf-8")

# Passo 41: salva os KPIs em JSON.
# json.dumps transforma o dicionário em texto.
# indent=2 deixa o arquivo bonito, com quebra de linha.
# ensure_ascii=False mantém os acentos em português.
(PASTA_SAIDA / "kpis.json").write_text(
    json.dumps(kpis, ensure_ascii=False, indent=2), encoding="utf-8"
)

# Passo 42: mensagem final.
# Se chegou aqui, o pipeline rodou até o fim sem erro.
print("Pronto! Arquivos salvos em data/processed_estudo/")
print("  - os_limpo.csv")
print("  - os_categorias.csv")
print("  - kpis.json")
