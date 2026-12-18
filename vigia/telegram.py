"""Cliente do Telegram atrás de uma interface (`ClienteTelegram`), para os testes usarem um falso.

O token só existe dentro de `ClienteTelegramHttp` e nunca sai dele: toda mensagem de erro passa
por `_limpar`, e as exceções originais (cujo texto poderia conter a URL) não são encadeadas.
"""

import json
import urllib.error
import urllib.request
from typing import Protocol

TIMEOUT_PADRAO = 10.0  # segundos, em toda chamada HTTP


class ErroEnvio(Exception):
    """Falha ao enviar. A mensagem já é segura para log e para o banco (sem token)."""


class ClienteTelegram(Protocol):
    def enviar(self, texto: str) -> None:
        """Envia a mensagem. Retorna só se a API confirmou sucesso; senão levanta ErroEnvio."""


class ClienteTelegramHttp:
    def __init__(self, token: str, chat_id: str, timeout: float = TIMEOUT_PADRAO) -> None:
        self._token = token
        self._chat_id = chat_id
        self._timeout = timeout

    def __repr__(self) -> str:
        return "ClienteTelegramHttp(...)"

    def _limpar(self, texto: str) -> str:
        return texto.replace(self._token, "***") if self._token else texto

    def enviar(self, texto: str) -> None:
        url = f"https://api.telegram.org/bot{self._token}/sendMessage"
        corpo = json.dumps(
            {"chat_id": self._chat_id, "text": texto, "disable_web_page_preview": True}
        ).encode("utf-8")
        req = urllib.request.Request(
            url, data=corpo, method="POST", headers={"Content-Type": "application/json"}
        )
        try:
            with urllib.request.urlopen(req, timeout=self._timeout) as resp:
                dados = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            raise ErroEnvio(self._limpar(f"HTTP {e.code}: {self._descricao(e)}")) from None
        except (urllib.error.URLError, OSError) as e:  # inclui timeout
            raise ErroEnvio(self._limpar(f"falha de rede ({type(e).__name__})")) from None
        except ValueError:
            raise ErroEnvio("resposta da API não é JSON válido") from None
        if not isinstance(dados, dict) or dados.get("ok") is not True:
            descricao = dados.get("description", "sem descrição") if isinstance(dados, dict) else "resposta inesperada"
            raise ErroEnvio(self._limpar(f"API não confirmou o envio: {descricao}"))

    @staticmethod
    def _descricao(e: urllib.error.HTTPError) -> str:
        try:
            return str(json.loads(e.read().decode("utf-8")).get("description", e.reason))
        except Exception:  # corpo ausente ou não-JSON
            return str(e.reason)
