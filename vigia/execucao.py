"""Orquestra a persistência e o envio das notificações, e monta o resumo da execução.

Garantia de envio: at-least-once. Uma notificação só vira "enviada" depois de a API confirmar
(`ok: true`). Se o envio falhar, ou se o registro da conclusão falhar, ela continua pendente e
será reenviada; nesse segundo caso o Telegram já a recebeu, então pode haver mensagem duplicada.
"""

import sqlite3
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Callable

from vigia import banco
from vigia.mensagem import formatar_mensagem
from vigia.modelos import Analise
from vigia.telegram import ClienteTelegram, ErroEnvio

AVISO_SEM_TELEGRAM = "Telegram não configurado, envio ignorado"
LIMITE_ATRASO = timedelta(hours=24)

Relogio = Callable[[], datetime]


def agora_utc() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class Resumo:
    novas: int = 0
    conhecidas: int = 0
    falhas_gravacao: int = 0
    enviadas: int = 0
    nao_registradas: int = 0  # enviadas ao Telegram, mas sem conseguir gravar a conclusão
    telegram_configurado: bool = True
    pendentes: list[banco.NotificacaoPendente] = field(default_factory=list)
    agora: datetime = field(default_factory=agora_utc)


def persistir(conn: sqlite3.Connection, analises: list[Analise], agora: datetime, resumo: Resumo) -> None:
    for a in analises:
        if not a.relevante:
            continue
        try:
            if banco.gravar_publicacao(conn, a, agora):
                resumo.novas += 1
            else:
                resumo.conhecidas += 1
        except sqlite3.Error:
            resumo.falhas_gravacao += 1  # a transação foi desfeita; segue para as demais


def enviar_pendentes(conn: sqlite3.Connection, cliente: ClienteTelegram, relogio: Relogio, resumo: Resumo) -> None:
    for n in banco.listar_pendentes(conn):
        try:
            cliente.enviar(formatar_mensagem(n))
        except ErroEnvio as e:
            erro = str(e)
        except Exception as e:  # nunca usa str(e): poderia carregar dados sensíveis
            erro = f"erro inesperado no envio ({type(e).__name__})"
        else:
            try:
                banco.marcar_enviada(conn, n.id, relogio())
                resumo.enviadas += 1
            except sqlite3.Error:
                resumo.nao_registradas += 1  # continua pendente; será reenviada (duplicata aceita)
            continue
        try:
            banco.registrar_falha(conn, n.id, erro, relogio())
        except sqlite3.Error:
            pass  # continua pendente de qualquer forma


def executar(
    conn: sqlite3.Connection, analises: list[Analise], cliente: ClienteTelegram | None, relogio: Relogio = agora_utc
) -> Resumo:
    resumo = Resumo(telegram_configurado=cliente is not None)
    persistir(conn, analises, relogio(), resumo)
    if cliente is not None:
        enviar_pendentes(conn, cliente, relogio, resumo)
    resumo.agora = relogio()
    resumo.pendentes = banco.listar_pendentes(conn)
    return resumo


def formatar_idade(delta: timedelta) -> str:
    minutos = max(int(delta.total_seconds() // 60), 0)
    dias, resto = divmod(minutos, 1440)
    horas, mins = divmod(resto, 60)
    if dias:
        return f"{dias} d {horas} h"
    if horas:
        return f"{horas} h {mins:02d} min"
    return f"{mins} min"


def banner_sem_telegram() -> str:
    barra = "!" * 72
    return f"{barra}\n!!! {AVISO_SEM_TELEGRAM} !!!\n{barra}"


def formatar_resumo(r: Resumo) -> str:
    linhas = ["=" * 72, "RESUMO DA EXECUÇÃO", "=" * 72]
    if not r.telegram_configurado:
        linhas.append(f"!!! {AVISO_SEM_TELEGRAM} !!!")
    linhas += [
        f"Novas:                {r.novas}",
        f"Já conhecidas:        {r.conhecidas}",
        f"Enviadas:             {r.enviadas}",
        f"Pendentes:            {len(r.pendentes)}",
    ]
    if r.falhas_gravacao:
        linhas.append(f"! Falhas ao gravar publicação (desfeitas): {r.falhas_gravacao}")
    if r.nao_registradas:
        linhas.append(
            f"! {r.nao_registradas} enviada(s) sem registro de conclusão: continuam pendentes e serão reenviadas (duplicata possível)."
        )
    for n in r.pendentes:
        idade = r.agora - n.criada_em
        marca = "⚠ " if idade > LIMITE_ATRASO else "  "
        linhas.append(f"{marca}há {formatar_idade(idade)} · {n.tentativas} tentativa(s) · {n.titulo[:50]}")
        if n.ultimo_erro:
            linhas.append(f"      último erro: {n.ultimo_erro}")
    if any(r.agora - n.criada_em > LIMITE_ATRASO for n in r.pendentes):
        linhas.append("⚠ = pendente há mais de 24 h (prazo do RNF01 em risco)")
    if not r.telegram_configurado:
        linhas.append(f"!!! {AVISO_SEM_TELEGRAM} !!!")
    return "\n".join(linhas) + "\n"
