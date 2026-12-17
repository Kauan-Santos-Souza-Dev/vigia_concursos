from vigia.__main__ import main


def test_diretorio_sem_xmls(tmp_path, capsys):
    assert main([str(tmp_path)]) == 0
    assert "Nenhum arquivo XML encontrado" in capsys.readouterr().out


def test_diretorio_inexistente(tmp_path, capsys):
    assert main([str(tmp_path / "nao_existe")]) == 2
    assert "não encontrado" in capsys.readouterr().err


def test_relatorio_lista_relevantes_e_erros_sem_interromper(tmp_path, criar_xml, capsys):
    criar_xml("bom.xml", (
        "<p>Torna pública a abertura de inscrições do concurso público para provimento de cargos.</p>"
        "<p>Analista de Banco de Dados</p><p>Graduação</p>"
    ), identifica="EDITAL Nº 7/2026", materia="500")
    (tmp_path / "ruim.xml").write_text("<xml><article>", encoding="utf-8")

    assert main([str(tmp_path)]) == 0
    saida = capsys.readouterr().out
    assert "EDITAL Nº 7/2026" in saida
    assert "Analista de Banco de Dados" in saida
    assert "Banco de dados" in saida  # a área aparece
    assert "Arquivos com erro:           1" in saida
    assert "ruim.xml" in saida
