"""Destino OpenBot: grava o AGENTS.md e as skills no workspace de cada agente.

Destino (gerado, nunca editar à mão):
  <workspace>/AGENTS.md                          instruções + *.local.md + _comum.md (item "Instruções" do perfil)
  <workspace>/.claude/skills/<skill>/SKILL.md    skills do agente (provedor Claude)
  <workspace>/.agents/skills/<skill>/SKILL.md    as mesmas, para outros provedores

O mapa slug -> workspace deste computador fica em Destinos/openbot/workspaces.local.json (fora do git).
Skills do próprio OpenBot (pasta com .openbot-managed.json) nunca são tocadas. Skill publicada por aqui leva o
marcador .publicado-pelo-vault.json; só essas são atualizadas ou removidas.
Publique entre tarefas: mudar o AGENTS.md no meio de uma conversa reenvia o arquivo inteiro a ela. Por isso
ocupado() lê o banco do OpenBot (só leitura) e o publicar.py não grava aqui com turno rodando (--forcar ignora).

Marcas de caminho: {{SKILL_DIR:<skill>}} = <workspace>/.claude/skills/<skill>; {{AGENT_HOME}} = <workspace>.
A descrição do perfil (colada à mão na interface) é a da ficha + a frase de descricao_perfil(); veja com
tools/publicar.py --descricoes.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import vault
from .vault import Agente, Skill

NOME = "openbot"
MAPA = vault.DESTINOS_DIR / "openbot" / "workspaces.local.json"
MARCADOR = ".publicado-pelo-vault.json"
MARCADOR_OPENBOT = ".openbot-managed.json"
PASTAS_SKILLS = (Path(".claude") / "skills", Path(".agents") / "skills")
LIMITE_DESCRICAO = 400   # Descrição do perfil, colada à mão na interface
FINAIS = ("completed", "failed", "interrupted")
TURNO_ESQUECIDO = timedelta(hours=12)   # turno "rodando" há mais que isso é sobra de app fechado; não trava


def falta_configurar() -> str | None:
    """O que falta para este destino existir neste computador, ou None."""
    return None if MAPA.exists() else f"falta {vault.rel(MAPA)}"


def _banco() -> Path:
    return Path(os.environ.get("OPENBOT_DB") or Path(os.environ.get("APPDATA", "")) / "OpenBot" / "openbot.db")


def ocupado(agora: datetime | None = None) -> tuple[str | None, list[str]]:
    """(motivo para não gravar ou None, avisos). Lê projection_turns só para leitura; na dúvida, não grava."""
    banco = _banco()
    if not banco.exists():
        return None, [f"não achei o banco do OpenBot ({banco}); publiquei sem conferir turnos."]
    try:
        con = sqlite3.connect(f"file:{banco.as_posix()}?mode=ro", uri=True, timeout=5)
        try:
            linhas = con.execute(
                f"select turn_id, status, started_at from projection_turns "
                f"where completed_at is null or status not in ({','.join('?' * len(FINAIS))})", FINAIS).fetchall()
        finally:
            con.close()
    except sqlite3.Error as e:
        return f"não consegui ler os turnos no banco do OpenBot ({e})", []
    agora = agora or datetime.now(timezone.utc)
    rodando, avisos = [], []
    for turno, status, inicio in linhas:
        try:
            quando = datetime.fromisoformat(str(inicio).replace("Z", "+00:00"))
        except ValueError:
            quando = agora
        if agora - quando > TURNO_ESQUECIDO:
            avisos.append(f"turno {turno} consta como '{status}' desde {inicio}: provável sobra, não travou a publicação.")
        else:
            rodando.append(f"{turno} ({status}, desde {inicio})")
    if rodando:
        return f"{len(rodando)} turno(s) rodando: {'; '.join(rodando)}", avisos
    return None, avisos


def descricao_perfil(ag: Agente) -> str:
    """Descrição do perfil no OpenBot: a da ficha + onde estão as regras e a quem recorrer sem elas."""
    if ag.delega:
        fim = "avise o usuário antes de agir."
    elif ag.reporta_a == "phoenix-a":
        fim = "pare e avise o Phoenix A."
    else:
        fim = "pare e avise o usuário."
    return (f"{ag.descricao} Regras completas no seu AGENTS.md (Instruções); "
            f"se elas não estiverem no contexto, {fim}")


def _pasta_skill(ws: Path):
    return lambda nome: (ws / PASTAS_SKILLS[0] / nome).as_posix()


def montar_agents_md(ag: Agente, comum: str, ws: Path) -> bytes:
    cab = (f"<!-- Gerado a partir do vault (Agentes/{ag.slug}). Não edite aqui: "
           f"edite no vault e rode tools/publicar.py. -->\n\n")
    txt = ag.instrucoes_para(NOME, comum, _pasta_skill(ws), home=ws.as_posix())
    return (cab + txt + "\n").encode("utf-8")


def montar_skill(s: Skill, ws: Path) -> dict[str, bytes]:
    """Arquivos da pasta da skill publicada no workspace ws: {caminho relativo: conteúdo}."""
    arquivos = s.anexos(_pasta_skill(ws))
    corpo = s.corpo_para(NOME, _pasta_skill(ws))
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
        descricao = descricao_perfil(ag)
        if len(descricao) > LIMITE_DESCRICAO:
            avisos.append(f"{slug}: descrição do perfil tem {len(descricao)} caracteres (meta: até {LIMITE_DESCRICAO}).")

        agents_md = montar_agents_md(ag, comum, ws)
        alvo = ws / "AGENTS.md"
        if not alvo.exists() or alvo.read_bytes() != agents_md:
            diferencas += 1
            mudancas.append("AGENTS.md " + ("criado" if not alvo.exists() else "atualizado"))
            if gravar:
                alvo.write_bytes(agents_md)

        desejadas = {n: montar_skill(skills[n], ws) for n in ag.skills}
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

        print(f"{slug:<14} {len(agents_md):>10} {len(agents_md) // 4:>8} {len(descricao):>9}  "
              f"{', '.join(ag.skills) or '(nenhuma)'}")
        for m in mudancas:
            print(f"{'':<16}{'-> ' if gravar else '?? '}{m}")
    return diferencas, estranhas, avisos


def descricoes(agentes: dict[str, Agente]) -> dict[str, str]:
    return {s: descricao_perfil(a) for s, a in agentes.items()}
