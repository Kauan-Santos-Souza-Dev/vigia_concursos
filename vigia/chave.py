"""Escolha da chave de deduplicação — o ÚNICO ponto do código que decide isso.

`idMateria` é o candidato mais plausível (ver docs/analise-xmls.md), mas só foi observado em
um dia de DOU. Se a validação com outras datas mostrar outro atributo melhor, troque apenas
esta função (e, se o formato mudar, planeje a migração das chaves já gravadas).
"""

from vigia.modelos import Materia


def chave_publicacao(materia: Materia) -> str:
    return f"dou:idMateria:{materia.id_materia}"
