"""Estruturas de dados compartilhadas entre as etapas do fluxo.

Cada etapa recebe e devolve estas estruturas, de modo que leitura, extração,
identificação, classificação e apresentação não precisem conhecer umas às outras.
"""

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path


class Area(str, Enum):
    """Áreas de atuação definidas na seção 7 dos requisitos."""

    DESENVOLVIMENTO = "Desenvolvimento de software e sistemas"
    INFRAESTRUTURA = "Infraestrutura, redes e operações"
    BANCO_DE_DADOS = "Banco de dados"
    DADOS_BI_IA = "Ciência de dados, BI e Inteligência Artificial"
    SEGURANCA = "Segurança da informação e cibernética"
    SUPORTE = "Suporte técnico e atendimento de TI"
    GOVERNANCA = "Governança, gestão e análise de negócios de TI"
    ARQUITETURA = "Arquitetura de software e soluções"
    AUDITORIA_PERICIA = "Auditoria de TI e perícia computacional"
    TELECOM = "Telecomunicações e engenharia de tecnologia"
    TI_GERAL = "TI geral"


@dataclass(frozen=True)
class Publicacao:
    """O conteúdo de um único arquivo XML (um elemento <article>)."""

    arquivo: Path
    id_artigo: str  # atributo `id`: identifica o arquivo/fragmento
    id_materia: str  # atributo `idMateria`: identifica a publicação
    id_oficio: str  # atributo `idOficio`: identifica o envio de origem
    tipo: str  # atributo `artType`
    orgao: str  # atributo `artCategory`
    data: str  # atributo `pubDate`
    secao: str  # atributo `pubName`
    url: str  # atributo `pdfPage`
    identifica: str  # <Identifica>: título; vazio nos fragmentos 2..n
    texto_html: str  # <Texto>: HTML vindo de CDATA
    fragmento: int  # 1 para arquivo único ou primeiro; 2.. para os seguintes


@dataclass(frozen=True)
class ErroLeitura:
    arquivo: Path
    motivo: str


@dataclass(frozen=True)
class Materia:
    """Uma publicação completa: um ou mais arquivos com o mesmo `idMateria`."""

    id_materia: str
    publicacoes: tuple[Publicacao, ...]
    texto: str  # texto puro, sem HTML, com os fragmentos concatenados em ordem

    @property
    def primeira(self) -> Publicacao:
        return self.publicacoes[0]

    @property
    def titulo(self) -> str:
        return self.primeira.identifica.strip() or "(sem título)"


@dataclass(frozen=True)
class Abertura:
    """Resultado da pergunta: 'isto é um edital que abre vagas/inscrições?'"""

    eh_abertura: bool
    tipo_selecao: str  # "efetivo", "temporário" ou "não identificado"
    docencia: bool
    sinais: tuple[str, ...]  # explica a decisão (para auditoria humana)


@dataclass(frozen=True)
class Cargo:
    nome: str
    areas: tuple[Area, ...]  # vazio = não relacionado a TI
    evidencia: str  # trecho que originou a classificação

    @property
    def eh_ti(self) -> bool:
        return bool(self.areas)


@dataclass(frozen=True)
class Analise:
    materia: Materia
    abertura: Abertura
    cargos: tuple[Cargo, ...] = field(default_factory=tuple)  # todos os extraídos
    cargos_detalhados: bool = True  # False: cargos não foram isolados no texto

    @property
    def cargos_ti(self) -> tuple[Cargo, ...]:
        return tuple(c for c in self.cargos if c.eh_ti)

    @property
    def relevante(self) -> bool:
        return self.abertura.eh_abertura and bool(self.cargos_ti)

    @property
    def confianca(self) -> str:
        """'alta' se os cargos de TI foram isolados; 'baixa' se inferidos do cabeçalho."""
        return "alta" if self.cargos_detalhados else "baixa"
