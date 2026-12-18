"""Critérios de aceitação da entrega 2, ponta a ponta (XML -> banco -> cliente falso)."""

import sqlite3
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

from tests.conftest import TEXTO_TI, ClienteFalso
from vigia import banco
from vigia.__main__ import main
from vigia.execucao import AVISO_SEM_TELEGRAM, formatar_resumo

T0 = datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc)


def _db(tmp_path):
    conn = sqlite3.connect(tmp_path / "teste.db")
    conn.row_factory = sqlite3.Row
    return conn


def _estado(tmp_path):
    return _db(tmp_path).execute("SELECT estado, tentativas, ultimo_erro FROM notificacoes").fetchall()


def test_reexecutar_na_mesma_pasta_nao_cria_nova_notificacao(tmp_path, criar_xml, cliente, capsys):
    criar_xml("a.xml", TEXTO_TI, materia="1")
    assert main([str(tmp_path)], cliente=cliente) == 0
    assert main([str(tmp_path)], cliente=cliente) == 0
    assert len(cliente.enviados) == 1
    assert len(_estado(tmp_path)) == 1
    saida = capsys.readouterr().out
    assert "Novas:                1" in saida and "Já conhecidas:        1" in saida


def test_falha_no_envio_fica_pendente_conta_tentativa_e_nao_derruba(tmp_path, criar_xml, capsys):
    criar_xml("a.xml", TEXTO_TI, materia="1")
    cliente = ClienteFalso(falhas=99, erro="Telegram fora do ar")
    assert main([str(tmp_path)], cliente=cliente) == 0
    assert main([str(tmp_path)], cliente=cliente) == 0
    (n,) = _estado(tmp_path)
    assert (n["estado"], n["tentativas"], n["ultimo_erro"]) == ("pendente", 2, "Telegram fora do ar")
    assert "Pendentes:            1" in capsys.readouterr().out


def test_nova_execucao_apos_falha_envia_e_marca_enviada(tmp_path, criar_xml):
    criar_xml("a.xml", TEXTO_TI, materia="1")
    main([str(tmp_path)], cliente=ClienteFalso(falhas=99))
    ok = ClienteFalso()
    main([str(tmp_path)], cliente=ok)
    (n,) = _estado(tmp_path)
    assert (n["estado"], n["tentativas"], n["ultimo_erro"]) == ("enviada", 2, None)
    assert len(ok.enviados) == 1


def test_pendente_antiga_e_enviada_mesmo_sem_xmls_na_pasta(tmp_path, criar_xml, capsys):
    criar_xml("a.xml", TEXTO_TI, materia="1")
    main([str(tmp_path)], cliente=ClienteFalso(falhas=99))
    vazia = tmp_path / "vazia"
    vazia.mkdir()
    ok = ClienteFalso()
    main([str(vazia)], cliente=ok)
    assert len(ok.enviados) == 1 and _estado(tmp_path)[0]["estado"] == "enviada"


def test_falha_ao_gravar_conclusao_continua_pendente_e_sera_reenviada(tmp_path, criar_xml, capsys):
    criar_xml("a.xml", TEXTO_TI, materia="1")

    class EnviaEBloqueiaRegistro(ClienteFalso):
        def enviar(self, texto):
            super().enviar(texto)
            # O Telegram já recebeu; agora o registro da conclusão vai falhar.
            c = sqlite3.connect(tmp_path / "teste.db")
            c.execute("CREATE TRIGGER trava BEFORE UPDATE ON notificacoes BEGIN SELECT RAISE(ABORT, 'disco cheio'); END")
            c.commit()
            c.close()

    primeiro = EnviaEBloqueiaRegistro()
    assert main([str(tmp_path)], cliente=primeiro) == 0
    assert _estado(tmp_path)[0]["estado"] == "pendente"
    assert "continuam pendentes e serão reenviadas" in capsys.readouterr().out

    c = _db(tmp_path)
    c.execute("DROP TRIGGER trava")
    c.commit()
    c.close()
    segundo = ClienteFalso()
    main([str(tmp_path)], cliente=segundo)
    assert _estado(tmp_path)[0]["estado"] == "enviada"
    assert len(primeiro.enviados) == 1 and len(segundo.enviados) == 1  # duplicata aceita (at-least-once)


def test_erro_inesperado_do_cliente_nao_vaza_texto_da_excecao(tmp_path, criar_xml):
    criar_xml("a.xml", TEXTO_TI, materia="1")

    class Quebrado:
        def enviar(self, texto):
            raise RuntimeError("detalhe sensível 123:ABC")

    assert main([str(tmp_path)], cliente=Quebrado()) == 0
    (n,) = _estado(tmp_path)
    assert n["estado"] == "pendente" and "123:ABC" not in n["ultimo_erro"] and "RuntimeError" in n["ultimo_erro"]


def test_publicacao_que_falha_ao_gravar_nao_impede_as_demais(tmp_path, criar_xml, cliente, capsys):
    criar_xml("a.xml", TEXTO_TI, materia="1")
    criar_xml("b.xml", TEXTO_TI, materia="2")
    main([str(tmp_path)], cliente=ClienteFalso())  # cria o banco
    c = _db(tmp_path)
    c.execute("DELETE FROM notificacoes"); c.execute("DELETE FROM classificacoes")
    c.execute("DELETE FROM cargos"); c.execute("DELETE FROM publicacoes")
    c.execute("CREATE TRIGGER t BEFORE INSERT ON publicacoes WHEN NEW.id_materia = '1' BEGIN SELECT RAISE(ABORT, 'x'); END")
    c.commit(); c.close()
    assert main([str(tmp_path)], cliente=cliente) == 1  # sinaliza a falha, mas processa a outra
    assert len(cliente.enviados) == 1
    assert "Falhas ao gravar" in capsys.readouterr().out


def test_sem_credenciais_aviso_em_destaque_e_repetido_no_resumo(tmp_path, criar_xml, capsys):
    criar_xml("a.xml", TEXTO_TI, materia="1")
    assert main([str(tmp_path)]) == 0
    saida = capsys.readouterr().out
    assert saida.count(AVISO_SEM_TELEGRAM) >= 2
    assert saida.index(AVISO_SEM_TELEGRAM) < saida.index("RESUMO DA EXECUÇÃO")  # destaque antes...
    assert AVISO_SEM_TELEGRAM in saida[saida.index("RESUMO DA EXECUÇÃO"):]  # ...e repetido no resumo
    assert _estado(tmp_path)[0]["estado"] == "pendente"


def test_resumo_destaca_pendentes_com_mais_de_24h(tmp_path, analisar_xml):
    conn = banco.conectar(tmp_path / "r.db")
    a = analisar_xml(TEXTO_TI, materia="1")
    banco.gravar_publicacao(conn, a, T0 - timedelta(hours=30))
    b = analisar_xml(TEXTO_TI, materia="2")
    banco.gravar_publicacao(conn, b, T0 - timedelta(hours=2, minutes=5))
    from vigia.execucao import Resumo

    resumo = Resumo(pendentes=banco.listar_pendentes(conn), agora=T0)
    linhas = formatar_resumo(resumo).splitlines()
    velha = next(l for l in linhas if "há 1 d 6 h" in l)
    nova = next(l for l in linhas if "há 2 h 05 min" in l)
    assert velha.startswith("⚠") and not nova.startswith("⚠")
    assert "mais de 24 h" in formatar_resumo(resumo)


def test_token_nao_aparece_em_nenhuma_saida(tmp_path, criar_xml, monkeypatch, capsys):
    token = "987654:TOKEN-ultra-secreto"
    monkeypatch.setenv("VIGIA_TELEGRAM_TOKEN", token)
    monkeypatch.setenv("VIGIA_TELEGRAM_CHAT_ID", "42")

    def falha(req, timeout=None):
        raise urllib.error.URLError(f"nao conectou em {req.full_url}")

    monkeypatch.setattr(urllib.request, "urlopen", falha)
    criar_xml("a.xml", TEXTO_TI, materia="1")
    assert main([str(tmp_path)]) == 0
    saida = capsys.readouterr()
    assert token not in saida.out and token not in saida.err
    assert "falha de rede" in saida.out  # o erro é mostrado, sem o segredo
    conteudo = b"".join(l.encode() for l in _db(tmp_path).iterdump())
    assert token.encode() not in conteudo and b"ultra-secreto" not in conteudo
