#!/usr/bin/env python3
"""Publica agentes e skills do vault em cada ferramenta (destino).

O vault guarda o conteúdo neutro (Agentes/, Skills/); cada destino em tools/publicador/ traduz para o formato
da sua ferramenta. Hoje: openbot e claude. Python 3.10+, sem dependências.

Uso:
  python tools/publicar.py                      valida e publica em todos os destinos
  python tools/publicar.py --destino openbot    só esse destino (openbot | claude)
  python tools/publicar.py --dry-run            mostra o que mudaria, sem gravar
  python tools/publicar.py --check              sai com código 1 se algum destino difere do vault
  python tools/publicar.py --validar            só valida o vault
  python tools/publicar.py --agente vega --agente rigel
  python tools/publicar.py --saida <pasta>      grava numa pasta de teste em vez dos lugares reais
  python tools/publicar.py --descricoes         mostra a descrição de cada agente em cada destino
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from publicador import claude, openbot, vault

DESTINOS = {openbot.NOME: openbot, claude.NOME: claude}


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except AttributeError:
            pass
    ap = argparse.ArgumentParser(description="Publica agentes e skills do vault em cada ferramenta.")
    ap.add_argument("--destino", action="append", choices=sorted(DESTINOS), help="pode repetir; padrão: todos")
    ap.add_argument("--dry-run", action="store_true", help="mostra o que mudaria, sem gravar")
    ap.add_argument("--check", action="store_true", help="só confere; código 1 se houver diferença")
    ap.add_argument("--validar", action="store_true", help="só valida o vault")
    ap.add_argument("--agente", action="append", help="slug do agente (pode repetir)")
    ap.add_argument("--saida", type=Path, help="pasta de teste no lugar dos destinos reais")
    ap.add_argument("--descricoes", action="store_true", help="mostra a descrição de cada agente por destino")
    args = ap.parse_args()
    gravar = not (args.dry_run or args.check)

    try:
        skills, agentes, comum = vault.carregar_skills(), vault.carregar_agentes(), vault.carregar_comum()
    except vault.ErroVault as e:
        print(f"ERRO: {e}", file=sys.stderr)
        return 2
    erros, avisos = vault.validar(skills, agentes, comum)
    for a in avisos:
        print(f"AVISO: {a}")
    for e in erros:
        print(f"ERRO: {e}", file=sys.stderr)
    if erros:
        print(f"{len(erros)} erro(s) no vault. Nada foi publicado.", file=sys.stderr)
        return 2
    print(f"Vault OK: {len(agentes)} agentes, {len(skills)} skills.")
    if args.validar:
        return 0
    if args.descricoes:
        for nome in args.destino or list(DESTINOS):
            print(f"\n== {nome}")
            for slug, d in DESTINOS[nome].descricoes(agentes).items():
                print(f"\n{slug} ({len(d)} caracteres)\n{d}")
        return 0

    slugs = args.agente or list(agentes)
    desconhecidos = [s for s in slugs if s not in agentes]
    if desconhecidos:
        print(f"ERRO: agente(s) fora de Agentes/: {', '.join(desconhecidos)}", file=sys.stderr)
        return 2

    total = 0
    for nome in args.destino or list(DESTINOS):
        print(f"\n== {nome}")
        try:
            saida = args.saida / nome if args.saida else None
            diferencas, estranhas, avisos_destino = DESTINOS[nome].publicar(
                skills, agentes, comum, slugs, gravar, saida)
        except vault.ErroVault as e:
            print(f"ERRO: {e}", file=sys.stderr)
            return 2
        for a in avisos_destino:
            print(f"AVISO: {a}")
        if args.check:
            if diferencas:
                print(f"DIFERENTE: {diferencas} item(ns) fora do vault. Rode sem --check para publicar.")
            if estranhas:
                print(f"DIFERENTE: {estranhas} skill(s) sem marcador (ver AVISO acima). Publicar não resolve: "
                      f"remova pela interface da ferramenta ou leve ao vault.")
            if not (diferencas or estranhas):
                print("OK: igual ao vault.")
            total += diferencas + estranhas
        elif args.dry_run:
            print(f"{diferencas} item(ns) mudariam. Nada foi gravado.")
        else:
            print(f"{diferencas} item(ns) publicados.")
    return 1 if (args.check and total) else 0


if __name__ == "__main__":
    sys.exit(main())
