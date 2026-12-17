"""Extração de conteúdo: HTML -> texto, agrupamento de fragmentos e candidatos a cargo."""

import re
import unicodedata
from collections import defaultdict
from dataclasses import dataclass
from html.parser import HTMLParser

from vigia.modelos import Materia, Publicacao

# --------------------------------------------------------------------------- texto


class _HtmlParaTexto(HTMLParser):
    """Converte HTML em linhas de texto: cada bloco/célula vira uma linha."""

    _QUEBRAM_LINHA = {"p", "br", "div", "tr", "td", "th", "li", "h1", "h2", "h3", "h4", "table"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.partes: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in self._QUEBRAM_LINHA:
            self.partes.append("\n")

    handle_startendtag = handle_starttag

    def handle_endtag(self, tag):
        if tag in self._QUEBRAM_LINHA:
            self.partes.append("\n")

    def handle_data(self, data):
        self.partes.append(data)


def html_para_texto(html: str) -> str:
    parser = _HtmlParaTexto()
    parser.feed(html)
    parser.close()
    linhas = (re.sub(r"[ \t\xa0]+", " ", l).strip() for l in "".join(parser.partes).split("\n"))
    return "\n".join(l for l in linhas if l)


def normalizar(texto: str) -> str:
    """Minúsculas e sem acentos, para comparações tolerantes a variações de grafia."""
    decomposto = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in decomposto if not unicodedata.combining(c)).lower()


# --------------------------------------------------------------------- agrupamento


def agrupar_materias(publicacoes: list[Publicacao]) -> list[Materia]:
    """Reúne os fragmentos de uma mesma publicação (mesmo `idMateria`).

    Publicações longas são divididas pelo DOU em vários arquivos (sufixo -1, -2...).
    Só o primeiro traz o título; os cargos podem estar em qualquer fragmento.
    """
    grupos: dict[str, list[Publicacao]] = defaultdict(list)
    for p in publicacoes:
        grupos[p.id_materia].append(p)

    materias = []
    for id_materia, itens in grupos.items():
        itens.sort(key=lambda p: (p.fragmento, p.arquivo.name))
        texto = "\n".join(html_para_texto(p.texto_html) for p in itens)
        materias.append(Materia(id_materia, tuple(itens), texto))
    return materias


# ------------------------------------------------------------------------- cargos


@dataclass(frozen=True)
class CargoBruto:
    """Candidato a cargo extraído do texto, ainda sem classificação."""

    nome: str
    contexto: str  # texto adicional usado para classificar (ex.: requisito de formação)


_INICIO_CARGO = re.compile(
    r"^(analista|tecnico|tecnologo|tecnologista|professor|engenheiro|auditor|perito|"
    r"pesquisador|especialista|assistente|programador|administrador|arquiteto|"
    r"cientista|desenvolvedor|operador|gestor|agente|oficial|docente)\b"
)
_CARGO_ROTULADO = re.compile(r"^cargos?\s*[:\-]\s*(.+)$")
_ROTULO_DOCENCIA = re.compile(
    r"^(area|subarea|disciplinas?|departamento|campo de conhecimento)\b"
)
_SO_ROTULO = re.compile(r"^(area|subarea|area de [a-z]+|disciplinas?)$")
_TAM_MAX_LINHA_CARGO = 200
_PALAVRAS_DOCENCIA = re.compile(r"\b(professor|docente|magisterio)")


def eh_docencia(texto_cabecalho: str) -> bool:
    return bool(_PALAVRAS_DOCENCIA.search(normalizar(texto_cabecalho)))


def _juntar_linhas_quebradas(linhas: list[str]) -> list[str]:
    """Une 'Cargo - Área X -' + 'Especialidade Y' (tabelas do DOU quebram a célula)."""
    juntas: list[str] = []
    i = 0
    while i < len(linhas):
        linha = linhas[i]
        if linha.endswith("-") and i + 1 < len(linhas) and len(linhas[i + 1]) <= 80:
            linha = f"{linha} {linhas[i + 1]}"
            i += 1
        juntas.append(linha)
        i += 1
    return juntas


def extrair_cargos(texto: str) -> list[CargoBruto]:
    """Heurística: procura linhas que parecem nomes de cargo ou áreas de docência.

    Limitação conhecida: editais que descrevem cargos só em anexos ou links
    externos não terão cargos aqui (ver README, "Limitações").
    """
    linhas = _juntar_linhas_quebradas(texto.split("\n"))
    docencia = eh_docencia("\n".join(linhas[:12]))
    cargos: dict[str, CargoBruto] = {}  # chave normalizada evita duplicatas

    def adicionar(nome: str, contexto: str = "") -> None:
        cargos.setdefault(normalizar(nome), CargoBruto(nome, contexto))

    for i, linha in enumerate(linhas):
        norm = normalizar(linha)
        proxima = linhas[i + 1] if i + 1 < len(linhas) else ""

        rotulado = _CARGO_ROTULADO.match(norm)
        if rotulado and len(linha) <= _TAM_MAX_LINHA_CARGO:
            adicionar(linha.split(":", 1)[-1].strip(" -"))
        elif _INICIO_CARGO.match(norm) and len(linha) <= _TAM_MAX_LINHA_CARGO:
            # a linha seguinte costuma trazer o requisito de formação do cargo
            contexto = "" if _INICIO_CARGO.match(normalizar(proxima)) else proxima
            adicionar(linha, contexto[:400])
        elif docencia and _ROTULO_DOCENCIA.match(norm) and len(linha) <= 400:
            valor = linha
            if _SO_ROTULO.match(norm.rstrip(": ")) and proxima:  # rótulo e valor em linhas separadas
                valor = f"{linha.rstrip(': ')}: {proxima}"
            adicionar(f"Docência — {valor}")
    return list(cargos.values())
