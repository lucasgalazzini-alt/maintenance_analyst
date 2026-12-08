"""
Manutenção — Pipeline (Tractian -> KPIs)
Aula 1: ETL na prática

O que este script faz, em 3 etapas clássicas de Engenharia de Dados:

1. EXTRACT (Extrair)
   Lê o arquivo original do Tractian. Ele vem em UTF-16, separado por TAB,
   com extensão .txt — não é um CSV limpo. Por isso precisamos dizer
   explicitamente encoding='utf-16' e sep='\t'.

2. TRANSFORM (Transformar / Limpar)
   - Converte Data de Vencimento para data de verdade. O Tractian mudou
     o formato no export de novembro: antes DD/MM/AAAA ("07/11/2026"),
     agora AAAA-MM-DD HH:MM ("2026-11-30 23:59"). O pipeline aceita os
     dois; a hora é descartada. "-" vira data ausente e entra na validação.
   - Converte Horas Estimadas/Apontadas (HH:MM:SS) para horas decimais
     Ex: 07:00:00 -> 7.0 | 00:25:00 -> 0.42
     "-" vira 0.0 e entra na validação como hora ausente (sem_horas_*).
   - Normaliza Status, Ativo, Local e Responsáveis
   - Responsável "-" vira vazio (dado ausente, não um técnico chamado "-")
   - Categoria pode ter vários valores separados por vírgula.
     Guardamos a lista completa e também a primeira como categoria_principal.
   - Remove duplicatas por ID (a chave da ordem de serviço)

3. LOAD (Carregar)
   Salva os dados limpos em:
   - data/processed/os_limpo.csv  (uma linha por OS)
   - data/processed/os_categorias.csv (uma linha por OS x categoria)
   - data/processed/kpis.json (totais para conferir com o dashboard)
   - data/processed/manutencao.db (SQLite, uma tabela limpa)

Como rodar:
    python3 src/pipeline.py
    python3 src/pipeline.py --input data/sample/raw_amostra_anonimizada.txt
"""

import argparse
import json
import sqlite3
from pathlib import Path

import pandas as pd

# --- Configuração ---
PROJECT_ROOT = Path(__file__).resolve().parent.parent
# Nesta versão publicável o padrão é a amostra anonimizada.
# Para o seu arquivo real (não versionado), passe --input data/raw/seu_arquivo.txt
DEFAULT_INPUT = PROJECT_ROOT / "data" / "sample" / "raw_amostra_anonimizada.txt"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

REQUIRED_COLS = [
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


def horas_para_decimal(valor: str) -> float:
    """Converte 'HH:MM:SS' para horas decimais. Ex: '07:30:00' -> 7.5"""
    if pd.isna(valor) or str(valor).strip() == "":
        return 0.0
    partes = str(valor).strip().split(":")
    try:
        h = int(partes[0])
        m = int(partes[1]) if len(partes) > 1 else 0
        s = int(partes[2]) if len(partes) > 2 else 0
        return round(h + m / 60 + s / 3600, 4)
    except ValueError:
        return 0.0


def limpar_texto(valor) -> str:
    """Remove espaços extras. Vira '' se for nulo."""
    if pd.isna(valor):
        return ""
    return str(valor).strip()


def main() -> None:
    parser = argparse.ArgumentParser(description="Pipeline de Manutenção - Tractian -> KPIs")
    parser.add_argument("--input", default=str(DEFAULT_INPUT), help="Arquivo original do Tractian")
    parser.add_argument("--output-dir", default=str(PROCESSED_DIR),
                        help="Pasta de saída (padrão: data/processed). Use data/sample para a amostra anonimizada.")
    args = parser.parse_args()
    output_dir = Path(args.output_dir)

    input_path = Path(args.input)
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"[1/4] EXTRACT — lendo {input_path.name} (UTF-16, separado por TAB)...")
    # dtype=str: lê tudo como texto primeiro, para não perder zeros nem quebrar datas
    df = pd.read_csv(input_path, sep="\t", encoding="utf-16", dtype=str, keep_default_na=False)
    # Remove BOM que pode vir grudado no nome da primeira coluna
    df.columns = [c.lstrip("\ufeff").strip() for c in df.columns]
    print(f"      Linhas lidas: {len(df)} | Colunas: {list(df.columns)}")

    # Validação 1: colunas obrigatórias
    faltando = [c for c in REQUIRED_COLS if c not in df.columns]
    if faltando:
        raise SystemExit(f"ERRO: colunas obrigatórias faltando: {faltando}")
    print("      Colunas obrigatórias: OK")

    print("[2/4] TRANSFORM — limpando e tipando os dados...")
    linhas_antes = len(df)

    # ID é a chave: vira número, remove duplicata
    df["ID"] = pd.to_numeric(df["ID"], errors="coerce")
    df = df.dropna(subset=["ID"])
    df["ID"] = df["ID"].astype(int)
    duplicados = linhas_antes - len(df.drop_duplicates(subset=["ID"]))
    df = df.drop_duplicates(subset=["ID"], keep="first")

    # Textos
    for col in ["Título", "Status", "Ativo", "Local", "Responsáveis", "Categoria"]:
        df[col] = df[col].map(limpar_texto)

    # Responsável "-" não é um técnico, é dado ausente
    df.loc[df["Responsáveis"] == "-", "Responsáveis"] = ""

    # Data de vencimento: dois formatos do Tractian.
    # Antes: DD/MM/AAAA ("07/11/2026"). No export de novembro:
    # AAAA-MM-DD HH:MM ("2026-11-30 23:59"). Tentamos o antigo
    # primeiro e, para o que sobrar (exceto "-"), o novo.
    # A hora é descartada (.dt.date) e "-" vira data ausente.
    datas = pd.to_datetime(
        df["Data de Vencimento"], format="%d/%m/%Y", errors="coerce"
    )
    sem_formato_antigo = datas.isna() & ~df["Data de Vencimento"].str.strip().isin(["-", ""])
    datas.loc[sem_formato_antigo] = pd.to_datetime(
        df.loc[sem_formato_antigo, "Data de Vencimento"],
        format="%Y-%m-%d %H:%M", errors="coerce",
    )
    df["data_vencimento"] = datas.dt.date

    # Horas HH:MM:SS -> decimal
    df["horas_estimadas"] = df["Total de Horas Estimadas"].map(horas_para_decimal)
    df["horas_apontadas"] = df["Total de Horas Apontadas"].map(horas_para_decimal)

    # Categoria: pode ter 1 ou várias, separadas por vírgula
    df["categorias_lista"] = df["Categoria"].map(
        lambda c: [x.strip() for x in str(c).split(",") if x.strip()] if c else []
    )
    df["categoria_principal"] = df["categorias_lista"].map(lambda lst: lst[0] if lst else "")
    df["n_categorias"] = df["categorias_lista"].map(len)

    # Validação 2: qualidade
    problemas = {
        "linhas_lidas": int(linhas_antes),
        "linhas_apos_dedup": int(len(df)),
        "ids_duplicados_removidos": int(duplicados),
        "datas_ausentes": int(df["data_vencimento"].isna().sum()),
        "sem_responsavel": int((df["Responsáveis"] == "").sum()),
        "sem_categoria": int((df["Categoria"] == "").sum()),
        # "-" em horas não é zero de verdade, é hora ausente. O total
        # soma 0.0 para essas linhas; a contagem abaixo deixa isso visível.
        "sem_horas_estimadas": int(df["Total de Horas Estimadas"].map(
            lambda v: str(v).strip() in ("-", "")).sum()),
        "sem_horas_apontadas": int(df["Total de Horas Apontadas"].map(
            lambda v: str(v).strip() in ("-", "")).sum()),
        "horas_estimadas_negativas": int((df["horas_estimadas"] < 0).sum()),
        "horas_apontadas_negativas": int((df["horas_apontadas"] < 0).sum()),
    }
    print(f"      Problemas encontrados: {problemas}")

    print("[3/4] KPIs — calculando a partir dos dados limpos (não de número fixo)...")
    total = len(df)
    concluidas = int((df["Status"] == "Concluída").sum())
    # Período: só as datas válidas contam para min/max. Com 117 OS sem
    # data de vencimento, min() direto na coluna quebra (mistura data
    # com vazio), por isso filtramos as válidas antes.
    datas_validas = df["data_vencimento"].dropna()
    kpis = {
        "periodo": {
            "data_min": str(datas_validas.min()) if len(datas_validas) else "",
            "data_max": str(datas_validas.max()) if len(datas_validas) else "",
            "total_os": total,
        },
        "status": df["Status"].value_counts().to_dict(),
        "taxa_conclusao_pct": round(concluidas / total * 100, 1) if total else 0,
        "horas_estimadas_total": round(float(df["horas_estimadas"].sum()), 2),
        "horas_apontadas_total": round(float(df["horas_apontadas"].sum()), 2),
        "horas_por_local": df.groupby("Local")["horas_apontadas"].sum().round(2).to_dict(),
        "os_por_categoria_principal": df["categoria_principal"].value_counts().head(10).to_dict(),
        # os_por_responsavel: conta POR TÉCNICO, não pela string exata.
        # Uma OS com "Tecnico_02, Tecnico_04" conta 1 vez para cada um
        # (explode por vírgula). Antes contava a string inteira: com
        # ela, "Tecnico_02" sozinho tinha 88, mas ele aparece em 105 OS.
        # Atenção: isto NÃO é a mesma contagem da modelagem — lá o
        # tecnico_id da fct é só o PRIMEIRO responsável (ver
        # docs/arquitetura.md, decisão 8 e limitação 2).
        "os_por_responsavel": (
            df[df["Responsáveis"] != ""]["Responsáveis"]
            .str.split(",").explode().str.strip()
        ).value_counts().head(10).to_dict(),
        "os_por_ativo": df["Ativo"].value_counts().head(10).to_dict(),
        "validacao": problemas,
    }
    print(f"      Total OS: {total} | Concluídas: {concluidas} ({kpis['taxa_conclusao_pct']}%)")
    print(f"      Horas estimadas: {kpis['horas_estimadas_total']}h | Apontadas: {kpis['horas_apontadas_total']}h")

    print("[4/4] LOAD — salvando dados limpos...")
    # Tabela principal: uma linha por OS
    cols_saida = [
        "ID", "Título", "Status", "Ativo", "Local", "Responsáveis",
        "Categoria", "categoria_principal", "n_categorias",
        "data_vencimento", "horas_estimadas", "horas_apontadas",
    ]
    df_limpo = df[cols_saida].sort_values("ID")
    df_limpo.to_csv(output_dir / "os_limpo.csv", index=False, encoding="utf-8")

    # Tabela explodida: uma linha por OS x categoria (para analisar categoria corretamente)
    df_cat = df[["ID", "categorias_lista"]].explode("categorias_lista")
    df_cat = df_cat.rename(columns={"categorias_lista": "categoria"})
    df_cat.to_csv(output_dir / "os_categorias.csv", index=False, encoding="utf-8")

    # KPIs em JSON
    (output_dir / "kpis.json").write_text(
        json.dumps(kpis, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # SQLite: banco local para consultas SQL
    db_path = output_dir / "manutencao.db"
    if db_path.exists():
        db_path.unlink()
    conn = sqlite3.connect(db_path)
    df_limpo.to_sql("fct_ordem_servico", conn, index=False, if_exists="replace")
    df_cat.to_sql("fct_os_categoria", conn, index=False, if_exists="replace")
    conn.close()

    print(f"      OK: os_limpo.csv ({len(df_limpo)} linhas)")
    print(f"      OK: os_categorias.csv ({len(df_cat)} linhas)")
    print(f"      OK: kpis.json")
    print(f"      OK: manutencao.db (tabelas fct_ordem_servico, fct_os_categoria)")
    print(f"\nPronto. Para conferir: cat {output_dir / 'kpis.json'}")


if __name__ == "__main__":
    main()
