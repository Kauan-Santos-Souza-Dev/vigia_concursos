"""Ponto de entrada: python -m vigia [diretório] [--detalhar-descartes]"""

import argparse
import sys
from pathlib import Path

from vigia.extracao import agrupar_materias
from vigia.identificacao import analisar_todas
from vigia.leitura import ler_diretorio
from vigia.relatorio import formatar_relatorio


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="vigia", description="Identifica oportunidades de TI em XMLs do DOU.")
    ap.add_argument("diretorio", nargs="?", default="dados", type=Path, help="pasta com os XMLs (padrão: dados)")
    ap.add_argument("--detalhar-descartes", action="store_true", help="lista também as aberturas sem relação com TI")
    args = ap.parse_args(argv)

    if not args.diretorio.is_dir():
        print(f"Diretório não encontrado: {args.diretorio}", file=sys.stderr)
        return 2

    publicacoes, erros = ler_diretorio(args.diretorio)
    analises = analisar_todas(agrupar_materias(publicacoes))
    total = len(publicacoes) + len(erros)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    if total == 0:
        print(f"Nenhum arquivo XML encontrado em {args.diretorio}.")
        return 0
    print(formatar_relatorio(analises, erros, total, args.detalhar_descartes))
    return 0


if __name__ == "__main__":
    sys.exit(main())
