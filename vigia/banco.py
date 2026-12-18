"""Persistência em SQLite: publicações relevantes, cargos, classificações e notificações.

Toda conexão nasce com `foreign_keys = ON`. As transações são explícitas (a conexão fica em
modo autocommit) para que cada publicação seja gravada por inteiro ou não seja gravada.
"""

import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from vigia.chave import chave_publicacao
from vigia.modelos import Analise

PENDENTE = "pendente"
ENVIADA = "enviada"

_ESQUEMA = """
CREATE TABLE IF NOT EXISTS publicacoes (
    id              INTEGER PRIMARY KEY,
    chave           TEXT    NOT NULL UNIQUE,
    id_materia      TEXT    NOT NULL,
    id_artigo       TEXT    NOT NULL,
    id_oficio       TEXT    NOT NULL,
    titulo          TEXT    NOT NULL,
    orgao           TEXT    NOT NULL,
    tipo_dou        TEXT    NOT NULL,
    tipo_selecao    TEXT    NOT NULL,
    docencia        INTEGER NOT NULL,
    confianca       TEXT    NOT NULL,
    data_publicacao TEXT    NOT NULL,
    url             TEXT    NOT NULL,
    arquivos        TEXT    NOT NULL,
    criada_em       TEXT    NOT NULL
);
CREATE TABLE IF NOT EXISTS cargos (
    id            INTEGER PRIMARY KEY,
    publicacao_id INTEGER NOT NULL REFERENCES publicacoes(id),
    nome          TEXT    NOT NULL,
    evidencia     TEXT    NOT NULL
);
CREATE TABLE IF NOT EXISTS classificacoes (
    cargo_id INTEGER NOT NULL REFERENCES cargos(id),
    area     TEXT    NOT NULL,
    PRIMARY KEY (cargo_id, area)
);
CREATE TABLE IF NOT EXISTS notificacoes (
    id                  INTEGER PRIMARY KEY,
    publicacao_id       INTEGER NOT NULL UNIQUE REFERENCES publicacoes(id),
    estado              TEXT    NOT NULL DEFAULT 'pendente' CHECK (estado IN ('pendente', 'enviada')),
    criada_em           TEXT    NOT NULL,
    tentativas          INTEGER NOT NULL DEFAULT 0,
    ultimo_erro         TEXT,
    ultima_tentativa_em TEXT,
    enviada_em          TEXT
);
"""


@dataclass(frozen=True)
class CargoGravado:
    nome: str
    areas: tuple[str, ...]


@dataclass(frozen=True)
class NotificacaoPendente:
    """Tudo o que é preciso para montar a mensagem, lido do banco (não dos XMLs)."""

    id: int
    titulo: str
    orgao: str
    tipo_selecao: str
    docencia: bool
    confianca: str
    url: str
    cargos: tuple[CargoGravado, ...]
    criada_em: datetime
    tentativas: int
    ultimo_erro: str | None


def conectar(caminho: str | Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(caminho), isolation_level=None)  # autocommit; BEGIN explícito
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(_ESQUEMA)
    return conn


@contextmanager
def transacao(conn: sqlite3.Connection):
    conn.execute("BEGIN")
    try:
        yield
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    conn.execute("COMMIT")


def gravar_publicacao(conn: sqlite3.Connection, analise: Analise, agora: datetime) -> bool:
    """Grava publicação + cargos + classificações + notificação pendente numa única transação.

    Devolve True se a publicação era nova, False se já era conhecida (nada é gravado).
    """
    m, p = analise.materia, analise.materia.primeira
    ts = agora.isoformat()
    with transacao(conn):
        cur = conn.execute(
            "INSERT OR IGNORE INTO publicacoes (chave, id_materia, id_artigo, id_oficio, titulo, orgao,"
            " tipo_dou, tipo_selecao, docencia, confianca, data_publicacao, url, arquivos, criada_em)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                chave_publicacao(m), m.id_materia, p.id_artigo, p.id_oficio, m.titulo, p.orgao, p.tipo,
                analise.abertura.tipo_selecao, int(analise.abertura.docencia), analise.confianca,
                p.data, p.url, "; ".join(x.arquivo.name for x in m.publicacoes), ts,
            ),
        )
        if cur.rowcount == 0:
            return False  # já conhecida; o `with` faz COMMIT de uma transação vazia
        pub_id = cur.lastrowid
        for cargo in analise.cargos_ti:
            c = conn.execute(
                "INSERT INTO cargos (publicacao_id, nome, evidencia) VALUES (?,?,?)",
                (pub_id, cargo.nome, cargo.evidencia),
            )
            for area in dict.fromkeys(cargo.areas):
                conn.execute("INSERT INTO classificacoes (cargo_id, area) VALUES (?,?)", (c.lastrowid, area.value))
        conn.execute("INSERT INTO notificacoes (publicacao_id, criada_em) VALUES (?,?)", (pub_id, ts))
    return True


def listar_pendentes(conn: sqlite3.Connection) -> list[NotificacaoPendente]:
    """Notificações pendentes, da mais antiga para a mais nova."""
    linhas = conn.execute(
        "SELECT n.id AS nid, n.criada_em AS ncriada, n.tentativas, n.ultimo_erro, p.id AS pid, p.titulo,"
        " p.orgao, p.tipo_selecao, p.docencia, p.confianca, p.url"
        " FROM notificacoes n JOIN publicacoes p ON p.id = n.publicacao_id"
        " WHERE n.estado = ? ORDER BY n.criada_em, n.id",
        (PENDENTE,),
    ).fetchall()
    resultado = []
    for r in linhas:
        cargos: dict[int, tuple[str, list[str]]] = {}
        for c in conn.execute(
            "SELECT c.id, c.nome, cl.area FROM cargos c LEFT JOIN classificacoes cl ON cl.cargo_id = c.id"
            " WHERE c.publicacao_id = ? ORDER BY c.id, cl.rowid",
            (r["pid"],),
        ):
            cargos.setdefault(c["id"], (c["nome"], []))
            if c["area"]:
                cargos[c["id"]][1].append(c["area"])
        resultado.append(
            NotificacaoPendente(
                id=r["nid"], titulo=r["titulo"], orgao=r["orgao"], tipo_selecao=r["tipo_selecao"],
                docencia=bool(r["docencia"]), confianca=r["confianca"], url=r["url"],
                cargos=tuple(CargoGravado(n, tuple(a)) for n, a in cargos.values()),
                criada_em=datetime.fromisoformat(r["ncriada"]), tentativas=r["tentativas"],
                ultimo_erro=r["ultimo_erro"],
            )
        )
    return resultado


def marcar_enviada(conn: sqlite3.Connection, notificacao_id: int, agora: datetime) -> None:
    ts = agora.isoformat()
    conn.execute(
        "UPDATE notificacoes SET estado = ?, enviada_em = ?, ultima_tentativa_em = ?,"
        " tentativas = tentativas + 1, ultimo_erro = NULL WHERE id = ?",
        (ENVIADA, ts, ts, notificacao_id),
    )


def registrar_falha(conn: sqlite3.Connection, notificacao_id: int, erro: str, agora: datetime) -> None:
    conn.execute(
        "UPDATE notificacoes SET tentativas = tentativas + 1, ultimo_erro = ?, ultima_tentativa_em = ?"
        " WHERE id = ?",
        (erro, agora.isoformat(), notificacao_id),
    )
