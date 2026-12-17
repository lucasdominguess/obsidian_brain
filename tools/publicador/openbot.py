"""Destino OpenBot: grava o AGENTS.md e as skills no workspace de cada agente.

Destino (gerado, nunca editar à mão):
  <workspace>/AGENTS.md                          instruções + *.local.md + _comum.md (item "Instruções" do perfil)
  <workspace>/.claude/skills/<skill>/SKILL.md    skills do agente (provedor Claude)
  <workspace>/.agents/skills/<skill>/SKILL.md    as mesmas, para outros provedores

O mapa slug -> workspace deste computador fica em Destinos/openbot/workspaces.local.json (fora do git).
Skills do próprio OpenBot (pasta com .openbot-managed.json) nunca são tocadas. Skill publicada por aqui leva o
marcador .publicado-pelo-vault.json; só essas são atualizadas ou removidas.
Publique entre tarefas: mudar o AGENTS.md no meio de uma conversa reenvia o arquivo inteiro a ela.
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

from . import vault
from .vault import Agente, Skill

NOME = "openbot"
MAPA = vault.DESTINOS_DIR / "openbot" / "workspaces.local.json"
MARCADOR = ".publicado-pelo-vault.json"
MARCADOR_OPENBOT = ".openbot-managed.json"
PASTAS_SKILLS = (Path(".claude") / "skills", Path(".agents") / "skills")
LIMITE_DESCRICAO = 400   # Descrição do perfil, colada à mão na interface


def montar_agents_md(ag: Agente, comum: str) -> bytes:
    cab = (f"<!-- Gerado a partir do vault (Agentes/{ag.slug}). Não edite aqui: "
           f"edite no vault e rode tools/publicar.py. -->\n\n")
    return (cab + ag.instrucoes_para(NOME, comum) + "\n").encode("utf-8")


def montar_skill(s: Skill) -> dict[str, bytes]:
    """Arquivos da pasta da skill publicada: {caminho relativo: conteúdo}."""
    arquivos = s.anexos()
    corpo = s.corpo_para(NOME)
    arquivos["SKILL.md"] = (f"---\nname: {s.nome}\ndescription: {vault.yaml_str(s.descricao)}\n---\n\n"
                            f"{corpo.rstrip()}\n").encode("utf-8")
    h = hashlib.sha256()
    for k in sorted(arquivos):
        h.update(k.encode() + b"\0" + arquivos[k])
    arquivos[MARCADOR] = (json.dumps({"fonte": vault.rel(s.pasta / "SKILL.md"), "sha256": h.hexdigest()[:16],
                                      "gerado_por": "tools/publicar.py"}, ensure_ascii=False,
                                     indent=2) + "\n").encode("utf-8")
    return arquivos


def _conteudo_atual(pasta: Path) -> dict[str, bytes]:
    if not pasta.is_dir():
        return {}
    return {p.relative_to(pasta).as_posix(): p.read_bytes() for p in pasta.rglob("*") if p.is_file()}


def _workspaces(saida: Path | None, slugs: list[str]) -> tuple[dict[str, Path], list[str]]:
    if saida is not None:
        return {s: saida / s for s in slugs}, []
    if not MAPA.exists():
        raise vault.ErroVault(f"falta {vault.rel(MAPA)}. Copie o workspaces.example.json ao lado e preencha "
                              f"as pastas dos workspaces deste computador.")
    mapa = json.loads(vault.ler(MAPA))
    pastas, avisos = {}, []
    for s in slugs:
        if not mapa.get(s):
            avisos.append(f"{s}: sem pasta em {MAPA.name}; pulado.")
        elif not Path(mapa[s]).is_dir():
            avisos.append(f"{s}: pasta não existe: {mapa[s]}; pulado.")
        else:
            pastas[s] = Path(mapa[s])
    return pastas, avisos


def publicar(skills: dict[str, Skill], agentes: dict[str, Agente], comum: str, slugs: list[str],
             gravar: bool, saida: Path | None = None) -> tuple[int, int, list[str]]:
    """Devolve (diferenças, skills estranhas, avisos)."""
    pastas, avisos = _workspaces(saida, slugs)
    if saida is not None and gravar:
        saida.mkdir(parents=True, exist_ok=True)
    diferencas = estranhas = 0
    print(f"{'agente':<14} {'AGENTS.md':>10} {'~tokens':>8} {'descrição':>9}  skills")
    for slug in slugs:
        if slug not in pastas:
            continue
        ag, ws = agentes[slug], pastas[slug]
        if gravar:
            ws.mkdir(parents=True, exist_ok=True)
        mudancas: list[str] = []
        for falta in ag.faltando_local():
            avisos.append(f"{slug}: falta {falta} (copie o .example.md ao lado e preencha); publicado sem ele.")
        if len(ag.descricao) > LIMITE_DESCRICAO:
            avisos.append(f"{slug}: descricao tem {len(ag.descricao)} caracteres (meta: até {LIMITE_DESCRICAO}).")

        agents_md = montar_agents_md(ag, comum)
        alvo = ws / "AGENTS.md"
        if not alvo.exists() or alvo.read_bytes() != agents_md:
            diferencas += 1
            mudancas.append("AGENTS.md " + ("criado" if not alvo.exists() else "atualizado"))
            if gravar:
                alvo.write_bytes(agents_md)

        desejadas = {n: montar_skill(skills[n]) for n in ag.skills}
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
                if _conteudo_atual(pasta) != arquivos:
                    diferencas += 1
                    mudancas.append(f"{raiz_rel.parts[0]}/{nome} " + ("criada" if not pasta.exists() else "atualizada"))
                    if gravar:
                        if pasta.exists():
                            shutil.rmtree(pasta)
                        for r, dados in arquivos.items():
                            destino = pasta / r
                            destino.parent.mkdir(parents=True, exist_ok=True)
                            destino.write_bytes(dados)
            if raiz.is_dir():
                for pasta in sorted(p for p in raiz.iterdir() if p.is_dir()):
                    if pasta.name in desejadas:
                        continue
                    if (pasta / MARCADOR).exists():
                        diferencas += 1
                        mudancas.append(f"{raiz_rel.parts[0]}/{pasta.name} removida")
                        if gravar:
                            shutil.rmtree(pasta)
                    elif not (pasta / MARCADOR_OPENBOT).exists():
                        # Sem marcador nenhum: criada pelo "skill learning" do OpenBot ou à mão.
                        estranhas += 1
                        avisos.append(f"{slug}: {raiz_rel.as_posix()}/{pasta.name} não veio do vault nem do OpenBot "
                                      f"(skill learning?). Leve o conteúdo ao vault ou remova pela interface.")

        print(f"{slug:<14} {len(agents_md):>10} {len(agents_md) // 4:>8} {len(ag.descricao):>9}  "
              f"{', '.join(ag.skills) or '(nenhuma)'}")
        for m in mudancas:
            print(f"{'':<16}{'-> ' if gravar else '?? '}{m}")
    return diferencas, estranhas, avisos
