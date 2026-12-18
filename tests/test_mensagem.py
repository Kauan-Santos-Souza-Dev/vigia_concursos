from datetime import datetime, timezone

from vigia.banco import CargoGravado, NotificacaoPendente
from vigia.mensagem import LIMITE_TELEGRAM, formatar_mensagem


def _n(cargos, confianca="alta"):
    return NotificacaoPendente(
        id=1, titulo="EDITAL Nº 1/2026", orgao="Orgao/Teste", tipo_selecao="temporário", docencia=True,
        confianca=confianca, url="http://exemplo/1", cargos=tuple(cargos),
        criada_em=datetime(2026, 12, 17, tzinfo=timezone.utc), tentativas=0, ultimo_erro=None,
    )


def test_mensagem_traz_identificacao_selecao_areas_cargos_e_link():
    texto = formatar_mensagem(_n([CargoGravado("Analista de Sistemas", ("Banco de dados", "Segurança"))]))
    for esperado in ("EDITAL Nº 1/2026", "temporário · docência", "Banco de dados; Segurança",
                     "Analista de Sistemas", "Link: http://exemplo/1"):
        assert esperado in texto
    assert "<" not in texto  # texto puro


def test_confianca_baixa_e_sinalizada():
    assert "conferir o edital" in formatar_mensagem(_n([CargoGravado("(x)", ())], "baixa"))


def test_mensagem_respeita_limite_do_telegram_e_mantem_o_link():
    cargos = [CargoGravado(f"Analista de Sistemas número {i} " + "x" * 80, ("Banco de dados",)) for i in range(200)]
    texto = formatar_mensagem(_n(cargos))
    assert len(texto) <= LIMITE_TELEGRAM
    assert "Link: http://exemplo/1" in texto and "(+" in texto
