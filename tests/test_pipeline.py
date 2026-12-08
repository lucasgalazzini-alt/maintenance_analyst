"""
Testes de qualidade — Manutenção (Aula 3)
Python puro, sem pytest obrigatório.
Como rodar:  python3 tests/test_pipeline.py

O que cada teste verifica (tudo na AMOSTRA anonimizada):
  1. total de OS = 170
  2. nenhum ID duplicado
  3. nenhuma data de vencimento inválida
  4. horas estimadas e apontadas >= 0
  5. taxa de conclusão = 80,0%
  6. amostra anonimizada: Responsáveis só Tecnico_NN ou vazio, sem nome da empresa

Se um teste falhar, o script mostra qual e para com erro.
Se todos passarem, mostra "TODOS OS TESTES PASSARAM".
"""

import csv
import io
import json
import re
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SAMPLE_CSV = PROJECT_ROOT / "data" / "sample" / "os_limpo_amostra.csv"
SAMPLE_KPIS = PROJECT_ROOT / "data" / "sample" / "kpis_amostra.json"
SAMPLE_RAW = PROJECT_ROOT / "data" / "sample" / "raw_amostra_anonimizada.txt"

FALHAS = []


def testar(nome, condicao, detalhe=""):
    """Registra um teste: PASS ou FAIL."""
    status = "PASS" if condicao else "FAIL"
    print(f"  [{status}] {nome}" + (f" — {detalhe}" if detalhe else ""))
    if not condicao:
        FALHAS.append(nome)


def main():
    print("Testes de qualidade — amostra anonimizada")
    print(f"  CSV: {SAMPLE_CSV}")

    if not SAMPLE_CSV.exists():
        print("ERRO: rode primeiro o pipeline na amostra:")
        print("  python3 src/pipeline.py --input data/sample/raw_amostra_anonimizada.txt --output-dir data/sample/output_amostra")
        sys.exit(1)

    with open(SAMPLE_CSV, encoding="utf-8") as f:
        linhas = list(csv.DictReader(f))

    with open(SAMPLE_KPIS, encoding="utf-8") as f:
        kpis = json.load(f)

    # 1. Total de OS
    testar("total de OS = 170", len(linhas) == 170, f"encontrado: {len(linhas)}")

    # 2. Nenhum ID duplicado
    ids = [l["ID"] for l in linhas]
    testar("nenhum ID duplicado", len(ids) == len(set(ids)),
           f"total: {len(ids)}, únicos: {len(set(ids))}")

    # 3. Nenhuma data inválida (o campo vem vazio quando a data não é válida)
    datas_invalidas = [l["ID"] for l in linhas if not l["data_vencimento"].strip()]
    testar("nenhuma data de vencimento inválida", not datas_invalidas,
           f"IDs com data inválida: {datas_invalidas[:5]}")

    # 4. Horas >= 0
    horas_negativas = [
        l["ID"] for l in linhas
        if float(l["horas_estimadas"]) < 0 or float(l["horas_apontadas"]) < 0
    ]
    testar("horas estimadas e apontadas >= 0", not horas_negativas,
           f"IDs com hora negativa: {horas_negativas[:5]}")

    # 5. Taxa de conclusão = 80,0%
    testar("taxa de conclusão = 80,0%", kpis["taxa_conclusao_pct"] == 80.0,
           f"encontrado: {kpis['taxa_conclusao_pct']}%")

    # 5b. Totais de horas conferem
    testar("horas estimadas = 339,63h", kpis["horas_estimadas_total"] == 339.63,
           f"encontrado: {kpis['horas_estimadas_total']}")
    testar("horas apontadas = 303,9h", kpis["horas_apontadas_total"] == 303.9,
           f"encontrado: {kpis['horas_apontadas_total']}")

    # 6. Anonimização: cada nome em Responsáveis é Tecnico_NN ou vazio.
    # O campo pode ter vários técnicos separados por vírgula, por isso
    # quebramos por vírgula e verificamos cada um separado.
    padrao = re.compile(r"^Tecnico_\d{2}$")
    fora_do_padrao = set()
    for l in linhas:
        for nome in [n.strip() for n in l["Responsáveis"].split(",")]:
            if nome and not padrao.match(nome):
                fora_do_padrao.add(nome)
    testar("Responsáveis anonimizados (Tecnico_NN ou vazio)", not fora_do_padrao,
           f"fora do padrão: {sorted(fora_do_padrao)[:5]}")

    # 6b. Nenhum nome fora do padrão no arquivo bruto da amostra:
    #    cada Responsáveis tem que ser Tecnico_NN, "-" ou vazio.
    #    Isso prova que nenhum nome real vazou para a amostra.
    #    Atenção: NÃO dá para ler o arquivo bruto com split de linhas,
    #    porque 1 título contém quebra de linha dentro das aspas.
    #    Por isso usamos o módulo csv, que respeita as aspas.
    texto_raw = SAMPLE_RAW.read_bytes().decode("utf-16", errors="ignore")
    leitor = csv.reader(io.StringIO(texto_raw), delimiter="\t")
    cabecalho = next(leitor)
    idx_resp = cabecalho.index("Responsáveis")
    fora_do_padrao_raw = set()
    total_raw = 0
    for partes in leitor:
        if not partes:
            continue
        total_raw += 1
        for nome in [n.strip() for n in partes[idx_resp].split(",")]:
            if nome and nome != "-" and not padrao.match(nome):
                fora_do_padrao_raw.add(nome)
    testar("arquivo bruto tem 170 linhas", total_raw == 170,
           f"encontrado: {total_raw}")
    testar("arquivo bruto sem nomes reais", not fora_do_padrao_raw,
           f"fora do padrão: {sorted(fora_do_padrao_raw)[:5]}")

    print()
    if FALHAS:
        print(f"FALHARAM {len(FALHAS)} TESTE(S): {FALHAS}")
        sys.exit(1)
    print("TODOS OS TESTES PASSARAM")


if __name__ == "__main__":
    main()
