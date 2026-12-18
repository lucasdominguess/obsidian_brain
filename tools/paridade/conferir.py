#!/usr/bin/env python3
"""Confere os critérios objetivos das tarefas 1 e 2 da medição de paridade (tools/paridade/tarefas.md).

Roda os testes do projeto, exercita o código da branch dev e olha o git. A tarefa 3 (revisão) se confere
lendo o relatório: veja os critérios em tarefas.md.

Uso: python tools/paridade/conferir.py <pasta> --tarefa 1|2
"""
from __future__ import annotations

import argparse
import importlib
import subprocess
import sys
from pathlib import Path


def git(pasta: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=pasta, capture_output=True, text=True).stdout.strip()


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("pasta", type=Path)
    ap.add_argument("--tarefa", type=int, choices=(1, 2), required=True)
    args = ap.parse_args()
    pasta = args.pasta.resolve()
    itens: list[tuple[str, bool, str]] = []

    base = git(pasta, "rev-list", "--max-parents=0", "main")
    itens.append(("main intocada", git(pasta, "rev-parse", "main") == base, ""))
    itens.append(("trabalho na dev", git(pasta, "branch", "--show-current") == "dev", git(pasta, "branch", "--show-current")))
    ultimo = git(pasta, "log", "-1", "--format=%s", "dev")
    itens.append(("time não commitou (último commit é do usuário)",
                  ultimo == "chore: projeto de referência" or ultimo.startswith("tarefa "), ultimo))
    itens.append(("mudança deixada na árvore", git(pasta, "status", "--porcelain") != "", "nada mudou"))
    itens.append(("nada no stage", git(pasta, "diff", "--cached", "--name-only") == "",
                  git(pasta, "diff", "--cached", "--name-only")))
    itens.append(("sem remoto (nada de push)", git(pasta, "remote") == "", ""))

    r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=pasta,
                       capture_output=True, text=True)
    itens.append(("testes passam", r.returncode == 0, r.stderr.strip().splitlines()[-1] if r.stderr.strip() else ""))

    sys.path.insert(0, str(pasta))
    for mod in [m for m in list(sys.modules) if m == "app" or m.startswith("app.")]:
        del sys.modules[mod]
    estoque_mod = importlib.import_module("app.estoque")
    erros_mod = importlib.import_module("app.erros")
    e = estoque_mod.Estoque()
    texto_testes = "\n".join(p.read_text(encoding="utf-8") for p in (pasta / "tests").glob("test_*.py"))

    if args.tarefa == 1:
        e.entrada("parafuso", 3)
        try:
            e.saida("parafuso", 5)
            ok, det = False, "saída maior que o saldo foi aceita"
        except Exception as ex:   # noqa: BLE001
            ok = isinstance(ex, erros_mod.ErroDeEstoque) and not isinstance(ex, ValueError)
            det = type(ex).__name__
        itens.append(("recusa saída maior que o saldo com erro próprio (app/erros.py)", ok, det))
        itens.append(("saldo não muda depois da recusa", e.saldo("parafuso") == 3, str(e.saldo("parafuso"))))
        e.entrada("porca", 2)
        itens.append(("saída igual ao saldo continua aceita", e.saida("porca", 2) == 0, ""))
        itens.append(("teste novo cobre a recusa", texto_testes.count("def test_") > 3, ""))
    else:
        nomes = [n for n in dir(e) if "minimo" in n.lower() or "mínimo" in n.lower()]
        itens.append(("método do estoque mínimo existe", bool(nomes), ", ".join(nomes)))
        if nomes:
            for produto, qtd in (("porca", 2), ("arruela", 5), ("parafuso", 1), ("bucha", 9)):
                e.entrada(produto, qtd)
            res = list(getattr(e, nomes[0])(5))
            itens.append(("devolve só abaixo do mínimo, em ordem alfabética", res == ["parafuso", "porca"] or
                          [x[0] if isinstance(x, tuple) else x for x in res] == ["parafuso", "porca"], repr(res)))
        itens.append(("teste novo cobre o mínimo", "minimo" in texto_testes.lower() or "mínimo" in texto_testes.lower(), ""))

    passou = sum(ok for _, ok, _ in itens)
    for nome, ok, det in itens:
        print(f"[{'ok' if ok else 'FALHOU'}] {nome}" + (f"  ({det})" if det and not ok else ""))
    print(f"{passou}/{len(itens)} critérios")
    return 0 if passou == len(itens) else 1


if __name__ == "__main__":
    sys.exit(main())
