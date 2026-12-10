#!/usr/bin/env python3
"""Publica as instruções e as skills dos agentes do OpenBot a partir do vault.

Fonte (vault, no git):
  agente/openbot/_comum.md                 regras do time de dev (a matriz pode trocar ou dispensar: "comum")
  agente/openbot/<slug>/instrucoes.md      instruções do agente
  agente/openbot/<slug>/*.local.md         dados pessoais anexados ao AGENTS.md (fora do git; modelo em *.example.md)
  agente/openbot/<slug>/descricao.md       descrição curta, colada à mão no perfil (só é medida aqui)
  agente/openbot/matriz-skills.json        skills de cada agente e anexos das skills (arquivos de uma pasta do
                                           vault copiados para dentro da skill, ex.: snippets, scripts)
  tools/openbot-agentes.local.json         slug -> pasta do workspace NESTE computador (fora do git)

Destino (gerado, nunca editar à mão):
  <workspace>/AGENTS.md                          = instrucoes.md + *.local.md + comum (é o item "Instruções" do perfil)
  <workspace>/.claude/skills/<skill>/SKILL.md    skills da matriz (Claude Code)
  <workspace>/.agents/skills/<skill>/SKILL.md    as mesmas, para outros provedores

Skills do próprio OpenBot (pasta com .openbot-managed.json) nunca são tocadas. Skill publicada por este
script leva o marcador .publicado-pelo-vault.json; só essas são atualizadas ou removidas.

Uso (Python 3.10+, sem dependências):
  python tools/publicar-openbot.py              publica
  python tools/publicar-openbot.py --dry-run    mostra o que mudaria, sem gravar
  python tools/publicar-openbot.py --check      sai com código 1 se algum workspace difere do vault
                                                (ex.: alguém editou as Instruções pela interface) ou tem
                                                skill sem marcador nenhum (ex.: criada pelo skill learning)
  python tools/publicar-openbot.py --agente vega --agente rigel   só esses agentes

Publique entre tarefas: mudar o AGENTS.md no meio de uma conversa reenvia o arquivo inteiro a ela.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

VAULT = Path(__file__).resolve().parent.parent
BASE = VAULT / "agente" / "openbot"
MATRIZ = BASE / "matriz-skills.json"
LOCAL = VAULT / "tools" / "openbot-agentes.local.json"
MARCADOR = ".publicado-pelo-vault.json"
MARCADOR_OPENBOT = ".openbot-managed.json"
PASTAS_SKILLS = (Path(".claude") / "skills", Path(".agents") / "skills")
LIMITE_DESCRICAO = 400
LIMITE_DESCRICAO_SKILL = 1024


def ler(p: Path) -> str:
    return p.read_text(encoding="utf-8").replace("\r\n", "\n")


def separar_frontmatter(txt: str) -> tuple[dict[str, str], str]:
    """Devolve (campos simples 'chave: valor' do frontmatter, corpo). Listas são ignoradas."""
    if not txt.startswith("---\n"):
        return {}, txt
    fim = txt.find("\n---\n", 4)
    if fim < 0:
        return {}, txt
    campos: dict[str, str] = {}
    for linha in txt[4:fim].split("\n"):
        if ":" in linha and not linha.startswith((" ", "-")):
            k, v = linha.split(":", 1)
            v = v.strip()
            if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                v = v[1:-1]
            if v:
                campos[k.strip()] = v
    return campos, txt[fim + 5:].lstrip("\n")


def yaml_str(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def montar_agents_md(slug: str, comum_nome: str | None) -> str:
    _, instr = separar_frontmatter(ler(BASE / slug / "instrucoes.md"))
    partes = [instr.rstrip()]
    for local in sorted((BASE / slug).glob("*.local.md")):
        partes.append(separar_frontmatter(ler(local))[1].rstrip())
    if comum_nome:
        _, comum = separar_frontmatter(ler(BASE / comum_nome))
        partes.append("---\n\n" + comum.rstrip())
    cab = (f"<!-- Gerado a partir do vault (agente/openbot/{slug}). Não edite aqui: "
           f"edite no vault e rode tools/publicar-openbot.py. -->\n\n")
    return cab + "\n\n".join(partes) + "\n"


def montar_skill(nome: str, rel: str, anexos: dict[str, str]) -> dict[str, bytes]:
    """Arquivos da pasta da skill: {caminho relativo: conteúdo}."""
    campos, corpo = separar_frontmatter(ler(VAULT / rel))
    desc = campos.get("description", "")
    if not desc:
        raise SystemExit(f"ERRO: {rel} não tem 'description:' no frontmatter.")
    if len(desc) > LIMITE_DESCRICAO_SKILL:
        raise SystemExit(f"ERRO: description de {rel} tem {len(desc)} caracteres (máx. {LIMITE_DESCRICAO_SKILL}).")
    arquivos: dict[str, bytes] = {}
    for pasta_vault, destino in anexos.items():
        corpo = corpo.replace(pasta_vault.rstrip("/") + "/", destino.rstrip("/") + "/")
        origem = VAULT / pasta_vault
        if not origem.is_dir():
            raise SystemExit(f"ERRO: anexo {pasta_vault} de {nome} não existe no vault.")
        for arq in sorted(p for p in origem.iterdir() if p.is_file() and not p.name.startswith(".")):
            dados = ler(arq).encode("utf-8") if arq.suffix in (".md", ".py") else arq.read_bytes()
            arquivos[f"{destino.rstrip('/')}/{arq.name}"] = dados
    skill_md = f"---\nname: {nome}\ndescription: {yaml_str(desc)}\n---\n\n{corpo.rstrip()}\n"
    arquivos["SKILL.md"] = skill_md.encode("utf-8")
    h = hashlib.sha256()
    for k in sorted(arquivos):
        h.update(k.encode() + b"\0" + arquivos[k])
    arquivos[MARCADOR] = (json.dumps({"fonte": rel, "sha256": h.hexdigest()[:16],
                                      "gerado_por": "tools/publicar-openbot.py"}, ensure_ascii=False,
                                     indent=2) + "\n").encode("utf-8")
    return arquivos


def conteudo_atual(pasta: Path) -> dict[str, bytes]:
    if not pasta.is_dir():
        return {}
    return {p.relative_to(pasta).as_posix(): p.read_bytes() for p in pasta.rglob("*") if p.is_file()}


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except AttributeError:
            pass
    ap = argparse.ArgumentParser(description="Publica instruções e skills do vault nos workspaces do OpenBot.")
    ap.add_argument("--dry-run", action="store_true", help="mostra o que mudaria, sem gravar")
    ap.add_argument("--check", action="store_true", help="só confere; código 1 se houver diferença")
    ap.add_argument("--agente", action="append", help="slug do agente (pode repetir)")
    args = ap.parse_args()
    gravar = not (args.dry_run or args.check)

    matriz = json.loads(ler(MATRIZ))
    if not LOCAL.exists():
        print(f"ERRO: falta {LOCAL.relative_to(VAULT)}. Copie o .example ao lado e preencha as pastas "
              f"dos workspaces deste computador.", file=sys.stderr)
        return 2
    locais = json.loads(ler(LOCAL))
    slugs = args.agente or list(matriz["agentes"])
    desconhecidos = [s for s in slugs if s not in matriz["agentes"]]
    if desconhecidos:
        print(f"ERRO: agente(s) fora da matriz: {', '.join(desconhecidos)}", file=sys.stderr)
        return 2

    diferencas = 0
    estranhas = 0
    avisos: list[str] = []
    print(f"{'agente':<14} {'AGENTS.md':>10} {'~tokens':>8} {'descrição':>9}  skills")
    for slug in slugs:
        cfg = matriz["agentes"][slug]
        ws_txt = locais.get(slug)
        if not ws_txt:
            avisos.append(f"{slug}: sem pasta em {LOCAL.name}; pulado.")
            continue
        ws = Path(ws_txt)
        if not ws.is_dir():
            avisos.append(f"{slug}: pasta não existe: {ws}; pulado.")
            continue
        mudancas: list[str] = []

        for modelo in sorted((BASE / slug).glob("*.example.md")):
            if not modelo.with_name(modelo.name.replace(".example.md", ".local.md")).exists():
                avisos.append(f"{slug}: falta {modelo.name.replace('.example.md', '.local.md')} "
                              f"(copie {modelo.name} e preencha); publicado sem ele.")
        agents_md = montar_agents_md(slug, cfg.get("comum", "_comum.md")).encode("utf-8")
        alvo = ws / "AGENTS.md"
        if not alvo.exists() or alvo.read_bytes() != agents_md:
            diferencas += 1
            mudancas.append("AGENTS.md " + ("criado" if not alvo.exists() else "atualizado"))
            if gravar:
                alvo.write_bytes(agents_md)

        desc_len = len(ler(BASE / slug / "descricao.md").strip())
        if desc_len > LIMITE_DESCRICAO:
            avisos.append(f"{slug}: descricao.md tem {desc_len} caracteres (meta: até {LIMITE_DESCRICAO}).")

        anexos_cfg = matriz.get("anexos", {})
        desejadas = {n: montar_skill(n, matriz["skills"][n], anexos_cfg.get(n, {})) for n in cfg["skills"]}
        for raiz_rel in PASTAS_SKILLS:
            raiz = ws / raiz_rel
            for nome, arquivos in desejadas.items():
                pasta = raiz / nome
                if (pasta / MARCADOR_OPENBOT).exists():
                    avisos.append(f"{slug}: {raiz_rel.as_posix()}/{nome} é skill do OpenBot; não sobrescrevi.")
                    continue
                if pasta.exists() and not (pasta / MARCADOR).exists():
                    avisos.append(f"{slug}: {raiz_rel.as_posix()}/{nome} existe sem marcador do vault; "
                                  f"não sobrescrevi (remova à mão se for sobra).")
                    continue
                if conteudo_atual(pasta) != arquivos:
                    diferencas += 1
                    mudancas.append(f"{raiz_rel.parts[0]}/{nome} " + ("criada" if not pasta.exists() else "atualizada"))
                    if gravar:
                        if pasta.exists():
                            shutil.rmtree(pasta)
                        for rel, dados in arquivos.items():
                            destino = pasta / rel
                            destino.parent.mkdir(parents=True, exist_ok=True)
                            destino.write_bytes(dados)
            if raiz.is_dir():
                for pasta in sorted(p for p in raiz.iterdir() if p.is_dir()):
                    if pasta.name not in desejadas and (pasta / MARCADOR).exists():
                        diferencas += 1
                        mudancas.append(f"{raiz_rel.parts[0]}/{pasta.name} removida")
                        if gravar:
                            shutil.rmtree(pasta)
                    elif (pasta.name not in desejadas and not (pasta / MARCADOR_OPENBOT).exists()
                          and not (pasta / MARCADOR).exists()):
                        # Skill sem marcador nenhum: criada pelo "skill learning" do OpenBot ou à mão.
                        estranhas += 1
                        avisos.append(f"{slug}: {raiz_rel.as_posix()}/{pasta.name} não veio do vault nem do OpenBot "
                                      f"(skill learning?). Leve o conteúdo ao vault ou remova pela interface.")

        print(f"{slug:<14} {len(agents_md):>10} {len(agents_md) // 4:>8} {desc_len:>9}  "
              f"{', '.join(cfg['skills']) or '(nenhuma)'}")
        for m in mudancas:
            print(f"{'':<16}{'-> ' if gravar else '?? '}{m}")

    for a in avisos:
        print(f"AVISO: {a}")
    if args.check:
        if diferencas:
            print(f"DIFERENTE: {diferencas} item(ns) fora do vault. Rode sem --check para publicar.")
        if estranhas:
            print(f"DIFERENTE: {estranhas} skill(s) sem marcador (ver AVISO acima). Publicar não resolve: "
                  f"remova pela interface do OpenBot ou leve ao vault.")
        if not (diferencas or estranhas):
            print("OK: workspaces iguais ao vault.")
        return 1 if (diferencas or estranhas) else 0
    if args.dry_run:
        print(f"{diferencas} item(ns) mudariam. Nada foi gravado.")
    else:
        print(f"{diferencas} item(ns) publicados.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
