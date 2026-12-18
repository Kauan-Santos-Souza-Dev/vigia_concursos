"""Configuração por variáveis de ambiente. Segredos nunca ficam em código nem no Git."""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping

VAR_TOKEN = "VIGIA_TELEGRAM_TOKEN"
VAR_CHAT = "VIGIA_TELEGRAM_CHAT_ID"
VAR_BANCO = "VIGIA_DB"
BANCO_PADRAO = "vigia.db"


@dataclass(frozen=True)
class ConfigTelegram:
    token: str = field(repr=False)
    chat_id: str = field(repr=False)


def ler_config_telegram(env: Mapping[str, str] | None = None) -> ConfigTelegram | None:
    env = os.environ if env is None else env
    token, chat = env.get(VAR_TOKEN, "").strip(), env.get(VAR_CHAT, "").strip()
    return ConfigTelegram(token, chat) if token and chat else None


def caminho_banco(argumento: Path | None, env: Mapping[str, str] | None = None) -> Path:
    env = os.environ if env is None else env
    return argumento or Path(env.get(VAR_BANCO) or BANCO_PADRAO)
