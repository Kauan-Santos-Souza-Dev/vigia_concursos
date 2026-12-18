import io
import json
import urllib.error
import urllib.request

import pytest

from vigia.telegram import ClienteTelegramHttp, ErroEnvio

TOKEN = "123456:SEGREDO-do-token"


class _Resp:
    def __init__(self, corpo):
        self._corpo = corpo

    def read(self):
        return self._corpo

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _cliente():
    return ClienteTelegramHttp(TOKEN, "42", timeout=3)


def test_sucesso_so_com_ok_true_e_usa_timeout(monkeypatch):
    vistos = {}

    def falso(req, timeout=None):
        vistos["timeout"], vistos["url"], vistos["corpo"] = timeout, req.full_url, json.loads(req.data)
        return _Resp(b'{"ok": true, "result": {}}')

    monkeypatch.setattr(urllib.request, "urlopen", falso)
    _cliente().enviar("oi")
    assert vistos["timeout"] == 3
    assert vistos["corpo"] == {"chat_id": "42", "text": "oi", "disable_web_page_preview": True}
    assert "parse_mode" not in vistos["corpo"]


@pytest.mark.parametrize("corpo", [b'{"ok": false, "description": "Bad Request"}', b"[]", b"nao e json", b'{"ok": "true"}'])
def test_resposta_sem_ok_true_e_falha(monkeypatch, corpo):
    monkeypatch.setattr(urllib.request, "urlopen", lambda req, timeout=None: _Resp(corpo))
    with pytest.raises(ErroEnvio):
        _cliente().enviar("oi")


def _levanta(excecao):
    def falso(req, timeout=None):
        raise excecao

    return falso


@pytest.mark.parametrize(
    "excecao",
    [
        urllib.error.URLError(f"falha em https://api.telegram.org/bot{TOKEN}/sendMessage"),
        TimeoutError(f"timeout em {TOKEN}"),
        urllib.error.HTTPError(
            f"https://api.telegram.org/bot{TOKEN}/sendMessage", 401, "Unauthorized", {},
            io.BytesIO(f'{{"ok": false, "description": "erro com {TOKEN}"}}'.encode()),
        ),
    ],
)
def test_erros_nao_vazam_o_token(monkeypatch, excecao):
    monkeypatch.setattr(urllib.request, "urlopen", _levanta(excecao))
    with pytest.raises(ErroEnvio) as info:
        _cliente().enviar("oi")
    assert TOKEN not in str(info.value) and TOKEN not in repr(info.value)
    assert info.value.__cause__ is None and info.value.__suppress_context__


def test_repr_do_cliente_nao_mostra_o_token():
    assert TOKEN not in repr(_cliente())
