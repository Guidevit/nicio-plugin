#!/usr/bin/env python3
# Reason to change: the directory's automatic text policy (what it flags in a plugin's files) changes.
"""Falha se um arquivo do plugin trouxer endereço, comando ou nome de arquivo de configuração.

O diretório de plugins do Claude recusou a versão 0.1.0 por esta política automática: o texto do
plugin não pode ter endereço web, domínio solto, e-mail, comando, gerenciador de pacotes, variável,
nome de arquivo de configuração, nome de hook ou nome de arquivo de agente.

Varre todo arquivo de texto do repositório, menos a licença e esta pasta (ferramenta de
desenvolvimento, não conteúdo do plugin). Nos arquivos de configuração do plugin, os campos de
link e o caminho do ícone ficam de fora, como a política permite.

Uso: python3 .github/verificar-texto.py [pasta]
"""
import json
import pathlib
import re
import sys

PADROES = {
    "endereço web": re.compile(r"https?://|www\."),
    "e-mail": re.compile(r"[^\s@]+@[^\s@]+"),
    "nome com ponto (domínio, arquivo ou código)": re.compile(r"[A-Za-z]\.[A-Za-z]"),
    "variável ou expansão": re.compile(r"\$[A-Za-z_{(]"),
    "opção de linha de comando": re.compile(r"(^|\s)--[a-z]"),
    "comando ou gerenciador de pacotes": re.compile(
        r"\b(npm|npx|pnpm|yarn|pip3?|brew|curl|wget|sudo|chmod)\b", re.I
    ),
    "instalação ou baixa de arquivo": re.compile(
        r"\b(install\w*|instal(e|es|ar|ação)|download\w*|bai(xe|xar))\b", re.I
    ),
    "nome de arquivo de configuração ou de agente": re.compile(
        r"mcp\.?json|settings|CLAUDE\.?md|AGENTS|plugin\.json", re.I
    ),
    "nome de hook ou opção do Claude Code": re.compile(
        r"SessionStart|PreToolUse|PostToolUse|allowedTools|user_config", re.I
    ),
    "código de caractere": re.compile(r"&#?\w+;"),
}
CAMPOS_DE_LINK = {
    "homepage", "repository", "documentationUrl", "supportUrl", "privacyPolicyUrl",
    "termsOfServiceUrl", "url",
}
CAMPOS_DE_CAMINHO = {"icon"}
FORA = {".git", ".github"}


def sem_campos_livres(no):
    """Tira de um JSON os campos que a política deixa fora: links e caminho do ícone."""
    if isinstance(no, dict):
        livres = CAMPOS_DE_LINK | CAMPOS_DE_CAMINHO
        return {k: sem_campos_livres(v) for k, v in no.items() if k not in livres}
    if isinstance(no, list):
        return [sem_campos_livres(v) for v in no]
    return no


def textos(raiz):
    """Cada arquivo de texto do plugin e o conteúdo que a varredura lê."""
    for caminho in sorted(raiz.rglob("*")):
        relativo = caminho.relative_to(raiz)
        if not caminho.is_file() or relativo.parts[0] in FORA or relativo.name == "LICENSE":
            continue
        try:
            conteudo = caminho.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        if caminho.suffix == ".json":
            conteudo = json.dumps(sem_campos_livres(json.loads(conteudo)), ensure_ascii=False, indent=1)
        yield relativo, conteudo


def achados(raiz):
    for relativo, conteudo in textos(raiz):
        for numero, linha in enumerate(conteudo.splitlines(), 1):
            for nome, padrao in PADROES.items():
                achado = padrao.search(linha)
                if achado:
                    yield f"{relativo}:{numero}: {nome}: «{achado.group(0).strip()}»"


def main():
    raiz = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    problemas = list(achados(raiz))
    arquivos = sum(1 for _ in textos(raiz))
    for problema in problemas:
        print(problema)
    if problemas:
        print(f"FALHOU: {len(problemas)} achado(s) em {arquivos} arquivo(s) varridos.")
        return 1
    print(f"OK: nada encontrado em {arquivos} arquivo(s) varridos.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
