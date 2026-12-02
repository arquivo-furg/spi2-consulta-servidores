"""Reduz o CSV tratado para caber no plano gratuito do Neon (1 GB por projeto).

A base completa (11 competências, ~12 milhões de linhas) ocupa cerca de 6 GB no
PostgreSQL com os índices. Este recorte mantém:

- todas as linhas de Aposentados, em todas as competências;
- todas as linhas de Carreiras/Cargos da competência mais recente (busca nacional);
- as linhas de Carreiras/Cargos das UFs escolhidas nas demais competências
  (consulta mês a mês).

Uso: python db/recorte_deploy.py --entrada output/tratado.csv --saida output/recorte.csv
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from prepare_data import HEADERS


def filter_rows(source: Path, destination: Path, full_month: str, history_ufs: set[str]) -> dict[str, int]:
    counts = {"lidas": 0, "aposentados": 0, "carreiras_competencia_completa": 0,
              "carreiras_historico_uf": 0, "descartadas": 0}
    with source.open(encoding="utf-8", newline="") as reader_file, \
            destination.open("w", encoding="utf-8", newline="") as writer_file:
        reader = csv.DictReader(reader_file)
        if tuple(reader.fieldnames or ()) != HEADERS:
            raise ValueError("cabecalho do arquivo tratado nao corresponde ao formato esperado")
        writer = csv.DictWriter(writer_file, fieldnames=HEADERS)
        writer.writeheader()
        for row in reader:
            counts["lidas"] += 1
            if row["origem"] == "aposentados":
                key = "aposentados"
            elif row["competencia"].startswith(full_month):
                key = "carreiras_competencia_completa"
            elif row["uf"] in history_ufs:
                key = "carreiras_historico_uf"
            else:
                counts["descartadas"] += 1
                continue
            counts[key] += 1
            writer.writerow(row)
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--entrada", type=Path, required=True, help="CSV gerado por prepare_data.py")
    parser.add_argument("--saida", type=Path, required=True)
    parser.add_argument("--competencia-completa", default="2026-07", help="AAAA-MM mantido para todas as UFs")
    parser.add_argument("--ufs-historico", default="RS", help="UFs mantidas em todas as competências, separadas por vírgula")
    args = parser.parse_args()

    ufs = {uf.strip().upper() for uf in args.ufs_historico.split(",") if uf.strip()}
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    try:
        counts = filter_rows(args.entrada, args.saida, args.competencia_completa, ufs)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(counts, ensure_ascii=False))


if __name__ == "__main__":
    main()
