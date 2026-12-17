#!/usr/bin/env python3
"""Mede o uso de tokens dos agentes do OpenBot que rodam no Claude Code.

Lê as transcrições em ~/.claude/projects/<pasta-do-workspace>/**/*.jsonl, usando o mapa slug -> workspace
de Destinos/openbot/workspaces.local.json. Agentes em outro provedor (ex.: Rigel no Copilot) não aparecem.

O valor em US$ é equivalente de preço de API, uma régua para comparar antes e depois. No plano de
assinatura o que conta é o limite de uso, que pesa mais para o Opus.

Uso (Python 3.10+, sem dependências):
  python tools/medir-tokens-openbot.py                         tudo, por agente
  python tools/medir-tokens-openbot.py --desde 2026-12-02T13:00   só chamadas a partir desse instante (UTC)
  python tools/medir-tokens-openbot.py --ate 2026-12-02T15:00
  python tools/medir-tokens-openbot.py --agente sagitario-a --por-sessao
  python tools/medir-tokens-openbot.py --ferramentas            conta as ferramentas usadas por agente
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

VAULT = Path(__file__).resolve().parent.parent
LOCAL = VAULT / "Destinos" / "openbot" / "workspaces.local.json"
PROJETOS = Path.home() / ".claude" / "projects"

# US$ por milhão de tokens: entrada, saída, cache lido. Escrita de cache: 1,25x a entrada (TTL 5 min)
# ou 2x (TTL 1 h). Preços de referência de 2026-12; confira na página de preços da Anthropic e ajuste aqui.
# Haiku 5.5 acima de 100 mil tokens de prompt custa 0,50/2,50; o script usa a faixa menor.
PRECOS = {
    "opus-5-5": (4.00, 20.00, 0.20),
    "sonnet-5-5": (2.00, 10.00, 0.10),
    "haiku-5-5": (0.10, 0.50, 0.01),
}


def preco(modelo: str):
    for chave, p in PRECOS.items():
        if chave in modelo:
            return p
    return None


def pasta_projeto(workspace: str) -> Path:
    return PROJETOS / re.sub(r"[^A-Za-z0-9]", "-", workspace)


def instante(s: str) -> datetime:
    dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


class Soma:
    def __init__(self):
        self.chamadas = 0
        self.entrada = self.saida = self.lido = self.escrito_5m = self.escrito_1h = 0
        self.custo = 0.0
        self.sem_preco = set()
        self.primeiro = self.ultimo = None

    def add(self, modelo: str, u: dict, ts: datetime | None):
        self.chamadas += 1
        cc = u.get("cache_creation") or {}
        e5 = cc.get("ephemeral_5m_input_tokens")
        e1 = cc.get("ephemeral_1h_input_tokens")
        if e5 is None and e1 is None:
            e5, e1 = u.get("cache_creation_input_tokens", 0) or 0, 0
        e5, e1 = e5 or 0, e1 or 0
        ent, sai, lid = u.get("input_tokens", 0) or 0, u.get("output_tokens", 0) or 0, u.get("cache_read_input_tokens", 0) or 0
        self.entrada += ent
        self.saida += sai
        self.lido += lid
        self.escrito_5m += e5
        self.escrito_1h += e1
        p = preco(modelo)
        if p:
            pin, pout, pread = p
            self.custo += (ent * pin + sai * pout + lid * pread + e5 * pin * 1.25 + e1 * pin * 2.0) / 1e6
        else:
            self.sem_preco.add(modelo)
        if ts:
            self.primeiro = ts if not self.primeiro or ts < self.primeiro else self.primeiro
            self.ultimo = ts if not self.ultimo or ts > self.ultimo else self.ultimo


def mil(n: int) -> str:
    return f"{n / 1e6:.2f} M" if n >= 1e6 else f"{n / 1e3:.0f} mil"


def linha(nome: str, s: Soma, modelos: str) -> str:
    custo = f"US$ {s.custo:6.2f}" + (" +?" if s.sem_preco else "")
    return (f"{nome:<22} {s.chamadas:>6} {mil(s.lido):>9} {mil(s.escrito_5m):>9} {mil(s.escrito_1h):>9} "
            f"{mil(s.entrada):>8} {mil(s.saida):>8}  {custo}  {modelos}")


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    ap = argparse.ArgumentParser(description="Uso de tokens dos agentes do OpenBot (Claude Code).")
    ap.add_argument("--desde", help="AAAA-MM-DD[THH:MM], UTC")
    ap.add_argument("--ate", help="AAAA-MM-DD[THH:MM], UTC")
    ap.add_argument("--agente", action="append", help="slug (pode repetir)")
    ap.add_argument("--por-sessao", action="store_true", help="detalha cada sessão (arquivo .jsonl)")
    ap.add_argument("--ferramentas", action="store_true", help="conta as ferramentas chamadas")
    args = ap.parse_args()
    desde = instante(args.desde) if args.desde else None
    ate = instante(args.ate) if args.ate else None

    if not LOCAL.exists():
        print(f"ERRO: falta {LOCAL.relative_to(VAULT)} (copie o .example e preencha).", file=sys.stderr)
        return 2
    locais = json.loads(LOCAL.read_text(encoding="utf-8"))
    slugs = args.agente or list(locais)

    cab = (f"{'agente / sessão':<22} {'chamad.':>6} {'cache lido':>9} {'escr. 5m':>9} {'escr. 1h':>9} "
           f"{'entrada':>8} {'saída':>8}  {'equivalente':<11}  modelos")
    print(cab)
    print("-" * len(cab))
    total = Soma()
    for slug in slugs:
        if slug.startswith("_") or slug not in locais:
            continue
        pasta = pasta_projeto(locais[slug])
        if not pasta.is_dir():
            print(f"{slug:<22} sem transcrições ({pasta.name})")
            continue
        soma, modelos = Soma(), collections.Counter()
        ferr = collections.Counter()
        sessoes: dict[str, Soma] = {}
        for arq in sorted(pasta.rglob("*.jsonl")):
            vistos: dict[str, tuple] = {}
            for txt in arq.open(encoding="utf-8", errors="replace"):
                try:
                    o = json.loads(txt)
                except json.JSONDecodeError:
                    continue
                if o.get("type") != "assistant":
                    continue
                m = o.get("message") or {}
                u = m.get("usage")
                if not u:
                    continue
                ts = instante(o["timestamp"]) if o.get("timestamp") else None
                if (desde and ts and ts < desde) or (ate and ts and ts > ate):
                    continue
                chave = m.get("id") or o.get("requestId") or o.get("uuid")
                antes = vistos.get(chave)
                nomes = [c.get("name", "?") for c in m.get("content", []) if c.get("type") == "tool_use"]
                if antes:
                    nomes = antes[3] + nomes
                vistos[chave] = (m.get("model", "?"), u, ts, nomes)
            if not vistos:
                continue
            s_arq = Soma()
            for modelo, u, ts, nomes in vistos.values():
                for alvo in (soma, s_arq, total):
                    alvo.add(modelo, u, ts)
                modelos[modelo] += 1
                ferr.update(nomes)
            sessoes[arq.relative_to(pasta).as_posix()] = s_arq
        if not soma.chamadas:
            print(f"{slug:<22} sem chamadas no período")
            continue
        nomes_mod = ", ".join(k.replace("claude-", "") for k, _ in modelos.most_common())
        print(linha(slug, soma, nomes_mod))
        if args.por_sessao:
            for nome, s in sessoes.items():
                periodo = f"{s.primeiro:%m-%d %H:%M}–{s.ultimo:%m-%d %H:%M} UTC" if s.primeiro else ""
                print(linha("  " + nome[:20], s, periodo))
        if args.ferramentas and ferr:
            print("  ferramentas: " + ", ".join(f"{n} {c}" for n, c in ferr.most_common(15)))
    print("-" * len(cab))
    print(linha("TOTAL", total, ""))
    if total.sem_preco:
        print(f"Sem preço na tabela (entram como +?): {', '.join(sorted(total.sem_preco))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
