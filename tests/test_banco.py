import sqlite3
from datetime import datetime, timezone

import pytest

from vigia import banco
from vigia.chave import chave_publicacao

AGORA = datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc)


def test_foreign_keys_ligadas_e_cargo_sem_publicacao_rejeitado(tmp_path):
    conn = banco.conectar(tmp_path / "x.db")
    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO cargos (publicacao_id, nome, evidencia) VALUES (999, 'x', 'y')")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO classificacoes (cargo_id, area) VALUES (999, 'x')")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO notificacoes (publicacao_id, criada_em) VALUES (999, 'x')")


def test_foreign_keys_ligadas_em_cada_conexao(tmp_path):
    banco.conectar(tmp_path / "x.db").close()
    assert banco.conectar(tmp_path / "x.db").execute("PRAGMA foreign_keys").fetchone()[0] == 1


def test_chave_vem_de_um_unico_ponto(analisar_xml):
    a = analisar_xml("<p>abertura de inscrições</p>", materia="777")
    assert chave_publicacao(a.materia) == "dou:idMateria:777"


def _analise_ti(analisar_xml, materia="1000"):
    from tests.conftest import TEXTO_TI

    a = analisar_xml(TEXTO_TI, materia=materia)
    assert a.relevante
    return a


def test_grava_publicacao_cargos_classificacoes_e_notificacao(tmp_path, analisar_xml):
    conn = banco.conectar(tmp_path / "x.db")
    assert banco.gravar_publicacao(conn, _analise_ti(analisar_xml), AGORA) is True
    assert conn.execute("SELECT COUNT(*) FROM publicacoes").fetchone()[0] == 1
    cargo = conn.execute("SELECT nome, evidencia FROM cargos").fetchone()
    assert cargo["nome"] == "Analista de Banco de Dados" and cargo["evidencia"]
    assert conn.execute("SELECT area FROM classificacoes").fetchone()["area"] == "Banco de dados"
    assert conn.execute("SELECT estado, tentativas FROM notificacoes").fetchone()[:] == ("pendente", 0)


def test_dedupe_nao_duplica_publicacao_nem_notificacao(tmp_path, analisar_xml):
    conn = banco.conectar(tmp_path / "x.db")
    a = _analise_ti(analisar_xml)
    assert banco.gravar_publicacao(conn, a, AGORA) is True
    assert banco.gravar_publicacao(conn, a, AGORA) is False
    for tabela in ("publicacoes", "cargos", "classificacoes", "notificacoes"):
        assert conn.execute(f"SELECT COUNT(*) FROM {tabela}").fetchone()[0] == 1


def test_erro_no_meio_da_transacao_nao_deixa_publicacao_pela_metade(tmp_path, analisar_xml):
    conn = banco.conectar(tmp_path / "x.db")
    # Falha no último passo (notificação): publicação, cargos e classificações já inseridos devem sumir.
    conn.execute(
        "CREATE TRIGGER falha BEFORE INSERT ON notificacoes BEGIN SELECT RAISE(ABORT, 'falha simulada'); END"
    )
    with pytest.raises(sqlite3.DatabaseError):
        banco.gravar_publicacao(conn, _analise_ti(analisar_xml), AGORA)
    for tabela in ("publicacoes", "cargos", "classificacoes", "notificacoes"):
        assert conn.execute(f"SELECT COUNT(*) FROM {tabela}").fetchone()[0] == 0
    assert not conn.in_transaction
