"""Ponto de entrada: python -m vigia [diretório] [--banco ARQUIVO] [--detalhar-descartes]"""

import argparse
import sys
from pathlib import Path

from vigia import banco
from vigia.config import caminho_banco, ler_config_telegram
from vigia.execucao import Relogio, agora_utc, banner_sem_telegram, executar, formatar_resumo
from vigia.extracao import agrupar_materias
from vigia.identificacao import analisar_todas
from vigia.leitura import ler_diretorio
from vigia.relatorio import formatar_relatorio
from vigia.telegram import ClienteTelegram, ClienteTelegramHttp


def main(
    argv: list[str] | None = None, cliente: ClienteTelegram | None = None, relogio: Relogio = agora_utc
) -> int:
    """`cliente` e `relogio` existem para os testes; na linha de comando vêm do ambiente."""
    ap = argparse.ArgumentParser(prog="vigia", description="Identifica oportunidades de TI em XMLs do DOU.")
    ap.add_argument("diretorio", nargs="?", default="dados", type=Path, help="pasta com os XMLs (padrão: dados)")
    ap.add_argument("--banco", type=Path, help="arquivo SQLite (padrão: $VIGIA_DB ou vigia.db)")
    ap.add_argument("--detalhar-descartes", action="store_true", help="lista também as aberturas sem relação com TI")
    args = ap.parse_args(argv)

    if not args.diretorio.is_dir():
        print(f"Diretório não encontrado: {args.diretorio}", file=sys.stderr)
        return 2

    if cliente is None:
        config = ler_config_telegram()
        if config is not None:
            cliente = ClienteTelegramHttp(config.token, config.chat_id)

    publicacoes, erros = ler_diretorio(args.diretorio)
    analises = analisar_todas(agrupar_materias(publicacoes))
    total = len(publicacoes) + len(erros)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    if total == 0:
        print(f"Nenhum arquivo XML encontrado em {args.diretorio}.")
    else:
        print(formatar_relatorio(analises, erros, total, args.detalhar_descartes))
    if cliente is None:
        print(banner_sem_telegram())

    conn = banco.conectar(caminho_banco(args.banco))
    try:
        resumo = executar(conn, analises, cliente, relogio)
    finally:
        conn.close()
    print(formatar_resumo(resumo))
    return 1 if resumo.falhas_gravacao else 0


if __name__ == "__main__":
    sys.exit(main())
