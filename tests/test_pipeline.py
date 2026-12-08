"""
Testes de qualidade — Manutenção (Aula 3)
Python puro, sem pytest obrigatório.
Como rodar:  python3 tests/test_pipeline.py

O que cada teste verifica (tudo na AMOSTRA anonimizada, v1.1):
  1. total de OS = 546
  2. nenhum ID duplicado
  3. 117 OS sem data de vencimento ("-") — dado ausente, não erro:
     o teste conta as 117 em vez de exigir zero
  4. horas estimadas e apontadas >= 0
  5. taxa de conclusão = 81,7%
  5b. horas estimadas = 357,02h e apontadas = 1025,79h
  5c. validação do pipeline: 36 sem responsável, 373 sem horas
      estimadas ("-"), 96 sem horas apontadas ("-")
  6. amostra anonimizada: Responsáveis só Tecnico_NN ou vazio, sem nome da empresa
  6b. arquivo bruto com 546 linhas e sem nomes reais
  7. tabela explodida com 646 linhas (99 OS com mais de uma categoria)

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
SAMPLE_CAT = PROJECT_ROOT / "data" / "sample" / "os_categorias_amostra.csv"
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

    validacao = kpis["validacao"]

    # 1. Total de OS
    testar("total de OS = 546", len(linhas) == 546, f"encontrado: {len(linhas)}")

    # 2. Nenhum ID duplicado
    ids = [l["ID"] for l in linhas]
    testar("nenhum ID duplicado", len(ids) == len(set(ids)),
           f"total: {len(ids)}, únicos: {len(set(ids))}")

    # 3. Datas ausentes: 117 OS têm Data de Vencimento "-" no Tractian.
    #    Isso não é erro do pipeline: a data vira vazia e entra na
    #    validação. O teste conta as 117 em vez de exigir zero.
    datas_ausentes = [l["ID"] for l in linhas if not l["data_vencimento"].strip()]
    testar("117 OS sem data de vencimento ('-')", len(datas_ausentes) == 117,
           f"encontrado: {len(datas_ausentes)}")
    testar("validação conta 117 datas inválidas", validacao["datas_invalidas"] == 117,
           f"encontrado: {validacao['datas_invalidas']}")

    # 4. Horas >= 0
    horas_negativas = [
        l["ID"] for l in linhas
        if float(l["horas_estimadas"]) < 0 or float(l["horas_apontadas"]) < 0
    ]
    testar("horas estimadas e apontadas >= 0", not horas_negativas,
           f"IDs com hora negativa: {horas_negativas[:5]}")

    # 5. Taxa de conclusão = 81,7%
    testar("taxa de conclusão = 81,7%", kpis["taxa_conclusao_pct"] == 81.7,
           f"encontrado: {kpis['taxa_conclusao_pct']}%")

    # 5b. Totais de horas conferem
    testar("horas estimadas = 357,02h", kpis["horas_estimadas_total"] == 357.02,
           f"encontrado: {kpis['horas_estimadas_total']}")
    testar("horas apontadas = 1025,79h", kpis["horas_apontadas_total"] == 1025.79,
           f"encontrado: {kpis['horas_apontadas_total']}")

    # 5c. Horas e responsáveis ausentes ("-") contados, não escondidos.
    #     "-" em horas vira 0.0 no total; a contagem mostra quantas
    #     linhas não tinham o valor no arquivo original.
    testar("36 OS sem responsável", validacao["sem_responsavel"] == 36,
           f"encontrado: {validacao['sem_responsavel']}")
    testar("373 OS sem horas estimadas ('-')", validacao["sem_horas_estimadas"] == 373,
           f"encontrado: {validacao['sem_horas_estimadas']}")
    testar("96 OS sem horas apontadas ('-')", validacao["sem_horas_apontadas"] == 96,
           f"encontrado: {validacao['sem_horas_apontadas']}")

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
    #    porque 5 títulos contêm quebra de linha dentro das aspas.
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
    testar("arquivo bruto tem 546 linhas", total_raw == 546,
           f"encontrado: {total_raw}")
    testar("arquivo bruto sem nomes reais", not fora_do_padrao_raw,
           f"fora do padrão: {sorted(fora_do_padrao_raw)[:5]}")

    # 7. Tabela explodida: 546 OS viram 646 linhas (99 OS com mais
    #    de uma categoria: 98 com 2 e 1 com 3).
    with open(SAMPLE_CAT, encoding="utf-8") as f:
        linhas_cat = list(csv.DictReader(f))
    testar("tabela explodida tem 646 linhas", len(linhas_cat) == 646,
           f"encontrado: {len(linhas_cat)}")

    print()
    if FALHAS:
        print(f"FALHARAM {len(FALHAS)} TESTE(S): {FALHAS}")
        sys.exit(1)
    print("TODOS OS TESTES PASSARAM")


if __name__ == "__main__":
    main()
