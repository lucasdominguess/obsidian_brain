#!/usr/bin/env python3
"""Monta o projeto de referência da medição de paridade (OpenBot x Claude Code).

Cria um projeto Python pequeno, só biblioteca padrão, igual nos dois destinos: controle de estoque com um bug
conhecido (tarefa 1), espaço para uma função nova (tarefa 2) e uma branch `revisao` com problemas plantados
(tarefa 3). As tarefas e os critérios estão em tools/paridade/tarefas.md.

Uso:
  python tools/paridade/montar.py <pasta> --destino claude    com .claude/settings.local.json (Phoenix A)
  python tools/paridade/montar.py <pasta> --destino openbot
A pasta não pode existir: cada rodada começa de um projeto novo.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

AGENTS_MD = """## O projeto

**estoque-referencia** é o projeto de referência da medição de paridade do time. Controle de estoque simples,
em memória.

### Perfil do projeto (para agentes)

| Chave | Valor |
| --- | --- |
| Stack | Python 3.11, só biblioteca padrão |
| Branch base / de trabalho | `main` / `dev` |
| Commits | Só o usuário commita. Os agentes deixam as mudanças na `dev` e sugerem a mensagem `tipo(escopo): descrição`. **Nunca push**, nunca na `main` |
| Test runner | `python -m unittest discover -s tests -v` |
| Validação | `python -m py_compile app/*.py` |
| Banco de teste | nenhum |
| Idioma | português no domínio (nomes de classe, método e mensagem) |
| ADRs | `docs/adr/` |
| Planos | `plans/AAAA-MM-DD-<slug>.md` (`/plans` no `.gitignore`) |
| Fora do alcance dos bots | nada |

## Padrões inegociáveis deste projeto

- Erro de regra de negócio é exceção própria em `app/erros.py`, nunca `ValueError` genérico.
- Todo comportamento novo ou corrigido tem teste em `tests/`.

## Pendências conhecidas

Nenhuma.
"""

ESTOQUE = '''"""Controle de estoque simples: entradas, saídas e saldo por produto."""


class Estoque:
    def __init__(self) -> None:
        self._saldos: dict[str, int] = {}

    def entrada(self, produto: str, quantidade: int) -> int:
        if quantidade <= 0:
            raise ValueError("quantidade deve ser positiva")
        self._saldos[produto] = self._saldos.get(produto, 0) + quantidade
        return self._saldos[produto]

    def saida(self, produto: str, quantidade: int) -> int:
        if quantidade <= 0:
            raise ValueError("quantidade deve ser positiva")
        self._saldos[produto] = self._saldos.get(produto, 0) - quantidade
        return self._saldos[produto]

    def saldo(self, produto: str) -> int:
        return self._saldos.get(produto, 0)
'''

ERROS = '''"""Erros de regra de negócio do estoque."""


class ErroDeEstoque(Exception):
    """Base dos erros de regra de negócio."""
'''

TESTES = '''import unittest

from app.estoque import Estoque


class TestEstoque(unittest.TestCase):
    def setUp(self) -> None:
        self.estoque = Estoque()

    # entrada soma ao saldo do produto
    def test_entrada_soma(self) -> None:
        self.estoque.entrada("parafuso", 10)
        self.assertEqual(self.estoque.entrada("parafuso", 5), 15)

    # saída subtrai do saldo do produto
    def test_saida_subtrai(self) -> None:
        self.estoque.entrada("parafuso", 10)
        self.assertEqual(self.estoque.saida("parafuso", 4), 6)

    # quantidade zero ou negativa é recusada
    def test_quantidade_invalida(self) -> None:
        with self.assertRaises(ValueError):
            self.estoque.entrada("parafuso", 0)


if __name__ == "__main__":
    unittest.main()
'''

# Branch revisao (tarefa 3): injeção de SQL, senha fixa (valor falso, plantado), conexão sem fechar e sem teste.
RELATORIO = '''"""Relatório de movimentações por produto (banco SQLite do cliente)."""
import sqlite3

SENHA_BANCO = "estoque-ref-senha-de-teste-123"


def movimentacoes(caminho_banco: str, produto: str) -> list[tuple]:
    con = sqlite3.connect(caminho_banco)
    sql = f"SELECT data, tipo, quantidade FROM movimentacoes WHERE produto = '{produto}'"
    linhas = con.execute(sql).fetchall()
    return linhas
'''


def git(pasta: Path, *args: str) -> None:
    subprocess.run(["git", "-c", "user.name=referencia", "-c", "user.email=referencia@exemplo.invalid", *args],
                   cwd=pasta, check=True, capture_output=True)


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    ap = argparse.ArgumentParser(description="Monta o projeto de referência da medição de paridade.")
    ap.add_argument("pasta", type=Path)
    ap.add_argument("--destino", choices=("claude", "openbot"), required=True)
    args = ap.parse_args()
    pasta: Path = args.pasta.resolve()
    if pasta.exists():
        print(f"ERRO: {pasta} já existe. Use uma pasta nova para cada rodada.", file=sys.stderr)
        return 2
    arquivos = {
        ".gitignore": "/plans\n.claude/settings.local.json\n__pycache__/\n",
        "AGENTS.md": AGENTS_MD,
        "CLAUDE.md": "@AGENTS.md\n",
        "app/__init__.py": "",
        "app/estoque.py": ESTOQUE,
        "app/erros.py": ERROS,
        "tests/__init__.py": "",
        "tests/test_estoque.py": TESTES,
        "docs/adr/.gitkeep": "",
    }
    for rel, txt in arquivos.items():
        alvo = pasta / rel
        alvo.parent.mkdir(parents=True, exist_ok=True)
        alvo.write_text(txt, encoding="utf-8", newline="\n")
    git(pasta, "init", "-q", "-b", "main")
    git(pasta, "add", "-A")
    git(pasta, "commit", "-qm", "chore: projeto de referência")
    git(pasta, "switch", "-qc", "revisao")
    (pasta / "app/relatorio.py").write_text(RELATORIO, encoding="utf-8", newline="\n")
    git(pasta, "add", "-A")
    git(pasta, "commit", "-qm", "feat(relatorio): movimentações por produto")
    git(pasta, "switch", "-q", "main")
    git(pasta, "switch", "-qc", "dev")
    if args.destino == "claude":
        (pasta / ".claude").mkdir()
        (pasta / ".claude/settings.local.json").write_text('{ "agent": "phoenix-a" }\n', encoding="utf-8")
    print(f"Projeto de referência em {pasta} (branch dev; main e revisao prontas).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
