from vigia.leitura import ler_arquivo, ler_diretorio


def test_xml_valido_extrai_atributos_e_elementos(criar_xml):
    caminho = criar_xml("a.xml", "<p>Olá</p>", identifica="EDITAL X", tipo="Edital",
                        materia="55", id_artigo="7", oficio="3", orgao="Min/Org")
    pub = ler_arquivo(caminho)
    assert (pub.id_materia, pub.id_artigo, pub.id_oficio) == ("55", "7", "3")
    assert pub.identifica == "EDITAL X"
    assert pub.tipo == "Edital" and pub.orgao == "Min/Org"
    assert pub.texto_html == "<p>Olá</p>"  # HTML preservado a partir do CDATA
    assert pub.fragmento == 1


def test_sufixo_do_nome_indica_fragmento(criar_xml):
    assert ler_arquivo(criar_xml("530_1_99-3.xml", "<p>x</p>")).fragmento == 3


def test_xml_invalido_nao_interrompe_os_demais(tmp_path, criar_xml):
    criar_xml("bom1.xml", "<p>um</p>", materia="1")
    (tmp_path / "quebrado.xml").write_text("<xml><article>", encoding="utf-8")
    (tmp_path / "sem_artigo.xml").write_text("<xml></xml>", encoding="utf-8")
    criar_xml("bom2.xml", "<p>dois</p>", materia="2")

    publicacoes, erros = ler_diretorio(tmp_path)

    assert sorted(p.id_materia for p in publicacoes) == ["1", "2"]
    assert sorted(e.arquivo.name for e in erros) == ["quebrado.xml", "sem_artigo.xml"]
    assert all(e.motivo for e in erros)


def test_diretorio_sem_xmls(tmp_path):
    (tmp_path / "foto.jpg").write_bytes(b"\xff\xd8")
    assert ler_diretorio(tmp_path) == ([], [])


def test_busca_em_subpastas(tmp_path, criar_xml):
    criar_xml("a.xml", "<p>x</p>", materia="1")
    sub = tmp_path / "2026-12-16-DO3"
    sub.mkdir()
    (sub / "b.xml").write_text((tmp_path / "a.xml").read_text(encoding="utf-8").replace('"1"', '"2"'), encoding="utf-8")
    publicacoes, _ = ler_diretorio(tmp_path)
    assert len(publicacoes) == 2
