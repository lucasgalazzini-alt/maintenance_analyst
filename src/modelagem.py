"""
Modelagem dimensional — Manutenção / Tractian (Aula 2)

O que este script faz, em português simples:
  Lê o CSV limpo (os_limpo.csv) e transforma em 6 tabelas no SQLite.

Por que 6 tabelas e não uma só?
  Porque cada coisa tem o seu lugar. Assim a pergunta fica fácil
  e o dado não se repete sem necessidade.

  dim_ativo      = a lista de máquinas (uma linha por ativo)
  dim_tecnico    = a lista de técnicos (uma linha por técnico)
  dim_categoria  = a lista de categorias (uma linha por categoria)
  dim_tempo      = a lista de datas (uma linha por dia)
  fct_ordem_servico = os fatos: uma linha por OS, com os números
    (horas estimadas, horas apontadas) e as chaves que ligam às dims.
  ponte_os_categoria = a ponte OS × categoria (uma linha por OS e
    categoria, porque uma OS pode ter várias categorias).

Chave primária (PK): identifica a linha. Ex: ID da OS.
Chave estrangeira (FK): aponta para outra tabela. Ex: ativo_id
  na fct aponta para id na dim_ativo.

Como rodar:
    python3 src/modelagem.py
    python3 src/modelagem.py --input data/sample/os_limpo_amostra.csv --db data/processed/modelo.db

Depois de rodar, o script imprime 3 consultas SQL de exemplo.
"""

import argparse
import sqlite3
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_INPUT = PROJECT_ROOT / "data" / "processed" / "os_limpo.csv"
DEFAULT_DB = PROJECT_ROOT / "data" / "processed" / "modelo.db"

# 3 consultas de exemplo — copie e cole no SQLite para treinar SQL.
CONSULTAS_EXEMPLO = [
    (
        "1) Top 10 ativos por número de OS",
        """
        SELECT a.ativo, COUNT(*) AS total_os
        FROM fct_ordem_servico f
        JOIN dim_ativo a ON a.id = f.ativo_id
        GROUP BY a.ativo
        ORDER BY total_os DESC
        LIMIT 10;
        """,
    ),
    (
        "2) Horas apontadas por técnico (só OS com responsável)",
        """
        SELECT t.tecnico, COUNT(*) AS total_os,
               ROUND(SUM(f.horas_apontadas), 2) AS horas_apontadas
        FROM fct_ordem_servico f
        JOIN dim_tecnico t ON t.id = f.tecnico_id
        GROUP BY t.tecnico
        ORDER BY horas_apontadas DESC
        LIMIT 10;
        """,
    ),
    (
        "3) OS por status e taxa de conclusão",
        """
        SELECT status, COUNT(*) AS total_os,
               ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM fct_ordem_servico), 1) AS pct
        FROM fct_ordem_servico
        GROUP BY status
        ORDER BY total_os DESC;
        """,
    ),
]


def main() -> None:
    parser = argparse.ArgumentParser(description="Modelagem dimensional - Manutenção")
    parser.add_argument("--input", default=str(DEFAULT_INPUT),
                        help="CSV limpo gerado pelo pipeline (os_limpo.csv)")
    parser.add_argument("--db", default=str(DEFAULT_DB),
                        help="Banco SQLite de saída (modelo.db)")
    args = parser.parse_args()

    input_path = Path(args.input)
    db_path = Path(args.db)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    print(f"[1/3] Lendo {input_path}...")
    df = pd.read_csv(input_path, encoding="utf-8")
    print(f"      Linhas: {len(df)}")

    # --- dim_ativo: uma linha por ativo, com o Local mais comum dele ---
    # groupby("Ativo") junta todas as OS do mesmo ativo.
    dim_ativo = (
        df.groupby("Ativo")["Local"]
        .agg(lambda s: s.mode().iloc[0] if len(s.mode()) else "")
        .reset_index()
        .rename(columns={"Ativo": "ativo", "Local": "local"})
        .sort_values("ativo")
        .reset_index(drop=True)
    )
    dim_ativo.insert(0, "id", range(1, len(dim_ativo) + 1))

    # --- dim_tecnico: uma linha por técnico ---
    # Responsáveis pode ter vários nomes separados por vírgula.
    # Por isso quebramos por vírgula e contamos cada nome separado.
    tecnicos = sorted({t.strip() for r in df["Responsáveis"].dropna() for t in str(r).split(",") if t.strip()})
    dim_tecnico = pd.DataFrame({"id": range(1, len(tecnicos) + 1), "tecnico": tecnicos})

    # --- dim_categoria: uma linha por categoria (tabela explodida) ---
    categorias = sorted({c.strip() for r in df["Categoria"].dropna() for c in str(r).split(",") if c.strip()})
    dim_categoria = pd.DataFrame({"id": range(1, len(categorias) + 1), "categoria": categorias})

    # --- dim_tempo: uma linha por data de vencimento ---
    datas = sorted(df["data_vencimento"].dropna().unique())
    dim_tempo = pd.DataFrame({"id": range(1, len(datas) + 1), "data": datas})
    # Extrai ano, mês e dia da data para facilitar filtros no dashboard.
    dim_tempo["ano"] = pd.to_datetime(dim_tempo["data"]).dt.year
    dim_tempo["mes"] = pd.to_datetime(dim_tempo["data"]).dt.month
    dim_tempo["dia"] = pd.to_datetime(dim_tempo["data"]).dt.day

    # --- Mapas nome -> id (para montar as chaves estrangeiras) ---
    mapa_ativo = dict(zip(dim_ativo["ativo"], dim_ativo["id"]))
    mapa_tecnico = dict(zip(dim_tecnico["tecnico"], dim_tecnico["id"]))
    mapa_tempo = dict(zip(dim_tempo["data"], dim_tempo["id"]))

    # --- fct_ordem_servico: uma linha por OS ---
    fct = pd.DataFrame({
        "id": df["ID"].astype(int),  # PK: o próprio ID do Tractian
        "titulo": df["Título"],
        "status": df["Status"],
        "ativo_id": df["Ativo"].map(mapa_ativo),  # FK -> dim_ativo
        "local": df["Local"],
        # Primeiro responsável da lista; vazio vira None (sem técnico)
        "tecnico_id": df["Responsáveis"].map(
            lambda r: mapa_tecnico.get(str(r).split(",")[0].strip()) if str(r).strip() else None
        ),
        "categoria_principal": df["categoria_principal"],
        "n_categorias": df["n_categorias"].astype(int),
        "data_id": df["data_vencimento"].map(mapa_tempo),  # FK -> dim_tempo
        "data_vencimento": df["data_vencimento"],
        "horas_estimadas": df["horas_estimadas"].astype(float),
        "horas_apontadas": df["horas_apontadas"].astype(float),
    })

    # Int64 (com I maiúsculo) é inteiro que aceita vazio (None).
    # Sem isso, as 36 OS sem responsável fariam a coluna virar decimal (13.0).
    fct["tecnico_id"] = fct["tecnico_id"].astype("Int64")
    fct["data_id"] = fct["data_id"].astype("Int64")
    fct["ativo_id"] = fct["ativo_id"].astype("Int64")

    print("[2/3] Salvando no SQLite...")
    if db_path.exists():
        db_path.unlink()
    conn = sqlite3.connect(db_path)
    dim_ativo.to_sql("dim_ativo", conn, index=False)
    dim_tecnico.to_sql("dim_tecnico", conn, index=False)
    dim_categoria.to_sql("dim_categoria", conn, index=False)
    dim_tempo.to_sql("dim_tempo", conn, index=False)
    fct.to_sql("fct_ordem_servico", conn, index=False)
    # Tabela ponte OS x categoria: uma OS pode ter várias categorias.
    ponte = df[["ID"]].copy()
    ponte["categorias"] = df["Categoria"]
    linhas_ponte = []
    mapa_cat = dict(zip(dim_categoria["categoria"], dim_categoria["id"]))
    for _, row in df.iterrows():
        for c in [x.strip() for x in str(row["Categoria"]).split(",") if x.strip()]:
            linhas_ponte.append({"os_id": int(row["ID"]), "categoria_id": mapa_cat[c]})
    pd.DataFrame(linhas_ponte).to_sql("ponte_os_categoria", conn, index=False)
    conn.close()
    print(f"      OK: {db_path}")
    print(f"      dim_ativo: {len(dim_ativo)} | dim_tecnico: {len(dim_tecnico)} | "
          f"dim_categoria: {len(dim_categoria)} | dim_tempo: {len(dim_tempo)} | "
          f"fct_ordem_servico: {len(fct)} | ponte_os_categoria: {len(linhas_ponte)}")

    print("[3/3] Consultas SQL de exemplo:")
    conn = sqlite3.connect(db_path)
    for titulo, sql in CONSULTAS_EXEMPLO:
        print(f"\n-- {titulo}")
        print(sql.strip())
        for linha in conn.execute(sql):
            print("   ", linha)
    conn.close()
    print("\nPronto.")


if __name__ == "__main__":
    main()
