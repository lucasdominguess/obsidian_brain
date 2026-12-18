"""Destino Claude Code: skills, agentes e a trava do time na pasta de configuração do usuário (~/.claude).

Destino (gerado, nunca editar à mão):
  <claude>/skills/<skill>/SKILL.md   todas as skills publicáveis (globais: valem em qualquer projeto)
  <claude>/agents/<slug>.md          um subagente por agente; o que tem delega: true é a sessão principal
  <claude>/hooks/vault/trava.py      hook PreToolUse que aplica git/edita_projeto da ficha (ver trava.py)
  <agentes>/<slug>/                  pasta pessoal de cada agente ({{AGENT_HOME}}); só é criada, nunca apagada

Pastas deste computador em Destinos/claude/pastas.local.json (fora do git; modelo em pastas.example.json).
Modelo e esforço por papel em Destinos/claude/config.json.
Só mexe no que ele mesmo gravou: skill com .publicado-pelo-vault.json, agente com o cabeçalho MARCA_AGENTE.
Nunca toca skills/synced nem plugins (vêm da conta).

Tradução da ficha:
  delega: true          tools = Agent(<time>) + ferramentas de coordenação; sem Bash e sem Skill
  delega: false         disallowedTools: Agent (não abre outro agente)
  pre_carregar          skills: (conteúdo entra no contexto ao abrir o agente)
  git, edita_projeto    hook PreToolUse com trava.py --git <git> --escrita <livre|restrita>
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

from . import vault
from .vault import Agente, Skill

NOME = "claude"
CONFIG = vault.DESTINOS_DIR / "claude" / "config.json"
PASTAS = vault.DESTINOS_DIR / "claude" / "pastas.local.json"
MARCADOR = ".publicado-pelo-vault.json"
MARCA_AGENTE = "<!-- Gerado a partir do vault (Agentes/"
TRAVA = Path(__file__).with_name("trava.py")
INTOCAVEIS = {"synced"}
MATCHER = "Bash|PowerShell|Write|Edit|MultiEdit|NotebookEdit"
FERRAMENTAS_PRINCIPAL = ["SendMessage", "ToolSearch", "Read", "Edit", "Glob", "Grep", "AskUserQuestion"]
# Campos de skill do Claude Code que passam do vault para o SKILL.md publicado, se existirem lá.
CAMPOS_SKILL = ("when_to_use", "argument-hint", "arguments", "disable-model-invocation", "user-invocable",
                "allowed-tools", "disallowed-tools", "model", "effort", "context", "agent", "paths", "license",
                "compatibility")


# --- configuração ----------------------------------------------------------------------------------------

def _ler_json(p: Path) -> dict:
    return {k: v for k, v in json.loads(vault.ler(p)).items() if not k.startswith("_")}


def pastas(saida: Path | None) -> tuple[Path, Path, str]:
    """(pasta do Claude, raiz das pastas pessoais, python que roda a trava)."""
    if saida is not None:
        return saida / "claude", saida / "agentes", Path(sys.executable).as_posix()
    if not PASTAS.exists():
        raise vault.ErroVault(f"falta {vault.rel(PASTAS)}. Copie o pastas.example.json ao lado e preencha.")
    cfg = _ler_json(PASTAS)
    if not cfg.get("agentes"):
        raise vault.ErroVault(f"{vault.rel(PASTAS)}: falta 'agentes' (raiz das pastas pessoais dos agentes)")
    claude = Path(cfg.get("claude") or Path.home() / ".claude")
    return claude, Path(cfg["agentes"]), (cfg.get("python") or Path(sys.executable).as_posix())


def falta_configurar() -> str | None:
    """O que falta para este destino existir neste computador, ou None."""
    return None if PASTAS.exists() else f"falta {vault.rel(PASTAS)}"


def modelo(ag: Agente, cfg: dict) -> dict:
    base = dict(cfg.get("principal" if ag.delega else "execucao") or {})
    base.update((cfg.get("por_agente") or {}).get(ag.slug) or {})
    return {k: v for k, v in base.items() if k in ("model", "effort") and v}


# --- montagem --------------------------------------------------------------------------------------------

def _yaml(chave: str, valor, recuo: str = "") -> list[str]:
    if isinstance(valor, bool):
        return [f"{recuo}{chave}: {'true' if valor else 'false'}"]
    if isinstance(valor, list):
        return [f"{recuo}{chave}:"] + [f"{recuo}  - {vault.yaml_str(str(v))}" for v in valor]
    return [f"{recuo}{chave}: {vault.yaml_str(str(valor))}"]


def _arg(s: str) -> str:
    return f'"{s}"' if " " in s else s


def _pasta_skill(claude: Path):
    return lambda nome: (claude / "skills" / nome).as_posix()


def montar_skill(s: Skill, claude: Path) -> dict[str, bytes]:
    arquivos = s.anexos(_pasta_skill(claude))
    linhas = ["---", f"name: {s.nome}", f"description: {vault.yaml_str(s.descricao)}"]
    for campo in CAMPOS_SKILL:
        if s.campos.get(campo) is not None:
            linhas += _yaml(campo, s.campos[campo])
    corpo = s.corpo_para(NOME, _pasta_skill(claude))
    arquivos["SKILL.md"] = ("\n".join(linhas + ["---", "", corpo.rstrip(), ""])).encode("utf-8")
    h = hashlib.sha256()
    for k in sorted(arquivos):
        h.update(k.encode() + b"\0" + arquivos[k])
    arquivos[MARCADOR] = (json.dumps({"fonte": vault.rel(s.pasta / "SKILL.md"), "sha256": h.hexdigest()[:16],
                                      "gerado_por": "tools/publicar.py"}, ensure_ascii=False,
                                     indent=2) + "\n").encode("utf-8")
    return arquivos


def comando_trava(ag: Agente, claude: Path, home: Path, python: str) -> str:
    return (f"{_arg(python)} {_arg((claude / 'hooks' / 'vault' / 'trava.py').as_posix())} --agente {ag.slug} --git {ag.git} "
            f"--escrita {'livre' if ag.edita_projeto else 'restrita'} --home {_arg(home.as_posix())}")


def montar_agente(ag: Agente, agentes: dict[str, Agente], comum: str, cfg: dict, claude: Path, home: Path,
                  python: str) -> bytes:
    linhas = ["---", f"name: {ag.slug}", f"description: {vault.yaml_str(ag.descricao)}"]
    for k, v in modelo(ag, cfg).items():
        linhas.append(f"{k}: {v}")
    if ag.delega:
        time = ", ".join(s for s in agentes if s != ag.slug)
        linhas.append(f"tools: Agent({time}), " + ", ".join(FERRAMENTAS_PRINCIPAL))
    else:
        linhas.append("disallowedTools: Agent")
    if ag.pre_carregar:
        linhas += ["skills:"] + [f"  - {s}" for s in ag.pre_carregar]
    linhas += ["hooks:", "  PreToolUse:", f"    - matcher: {vault.yaml_str(MATCHER)}", "      hooks:",
               "        - type: command",
               f"          command: {vault.yaml_str(comando_trava(ag, claude, home, python))}", "---", ""]
    cab = (f"{MARCA_AGENTE}{ag.slug}) por tools/publicar.py. Não edite aqui: edite no vault e publique de novo. -->"
           f"\n\n")
    txt = ag.instrucoes_para(NOME, comum, _pasta_skill(claude), home=home.as_posix())
    if ag.skills:
        txt += "\n\n## Suas skills\n" + "\n".join(
            f"- {s}" + (" (já carregada no seu contexto)" if s in ag.pre_carregar else "") for s in ag.skills)
        if set(ag.skills) - set(ag.pre_carregar):
            txt += "\n\nAs não carregadas você abre pela ferramenta `Skill`, só quando a tarefa pedir."
    return ("\n".join(linhas) + cab + txt + "\n").encode("utf-8")


# --- gravação --------------------------------------------------------------------------------------------

def _conteudo_atual(pasta: Path) -> dict[str, bytes]:
    if not pasta.is_dir():
        return {}
    return {p.relative_to(pasta).as_posix(): p.read_bytes() for p in pasta.rglob("*") if p.is_file()}


def _gravar_pasta(pasta: Path, arquivos: dict[str, bytes]) -> None:
    if pasta.exists():
        shutil.rmtree(pasta)
    for r, dados in arquivos.items():
        destino = pasta / r
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(dados)


def publicar(skills: dict[str, Skill], agentes: dict[str, Agente], comum: str, slugs: list[str],
             gravar: bool, saida: Path | None = None) -> tuple[int, int, list[str]]:
    """Devolve (diferenças, itens estranhos, avisos)."""
    claude, raiz_agentes, python = pastas(saida)
    cfg = _ler_json(CONFIG)
    avisos: list[str] = []
    diferencas = 0
    mudancas: list[str] = []

    # trava
    trava = {"trava.py": vault.ler(TRAVA).encode("utf-8")}
    trava[MARCADOR] = (json.dumps({"fonte": vault.rel(TRAVA), "gerado_por": "tools/publicar.py"},
                                  ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    pasta_trava = claude / "hooks" / "vault"
    if pasta_trava.exists() and not (pasta_trava / MARCADOR).exists():
        raise vault.ErroVault(f"{pasta_trava} existe sem marcador do vault; não sobrescrevo")
    if _conteudo_atual(pasta_trava) != trava:
        diferencas += 1
        mudancas.append("hooks/vault/trava.py " + ("criada" if not pasta_trava.exists() else "atualizada"))
        if gravar:
            _gravar_pasta(pasta_trava, trava)

    # skills: todas as publicáveis
    raiz_skills = claude / "skills"
    desejadas = {n: montar_skill(s, claude) for n, s in skills.items() if s.descricao}
    for nome, arquivos in desejadas.items():
        pasta = raiz_skills / nome
        if nome in INTOCAVEIS:
            avisos.append(f"skill {nome}: nome reservado pela conta; pulada.")
            continue
        if pasta.exists() and not (pasta / MARCADOR).exists():
            avisos.append(f"skills/{nome} existe sem marcador do vault; não sobrescrevi (remova à mão se for sobra).")
            continue
        if _conteudo_atual(pasta) != arquivos:
            diferencas += 1
            mudancas.append(f"skills/{nome} " + ("criada" if not pasta.exists() else "atualizada"))
            if gravar:
                _gravar_pasta(pasta, arquivos)
    if raiz_skills.is_dir():
        for pasta in sorted(p for p in raiz_skills.iterdir() if p.is_dir()):
            if pasta.name not in desejadas and pasta.name not in INTOCAVEIS and (pasta / MARCADOR).exists():
                diferencas += 1
                mudancas.append(f"skills/{pasta.name} removida")
                if gravar:
                    shutil.rmtree(pasta)

    # agentes
    raiz_ag = claude / "agents"
    print(f"{'agente':<14} {'bytes':>7} {'~tokens':>8} {'modelo':<14} pré-carregadas")
    for slug in slugs:
        ag = agentes[slug]
        home = raiz_agentes / slug
        for falta in ag.faltando_local():
            avisos.append(f"{slug}: falta {falta} (copie o .example.md ao lado e preencha); publicado sem ele.")
        dados = montar_agente(ag, agentes, comum, cfg, claude, home, python)
        alvo = raiz_ag / f"{slug}.md"
        m = modelo(ag, cfg)
        print(f"{slug:<14} {len(dados):>7} {len(dados) // 4:>8} {m.get('model', '-') + '/' + m.get('effort', '-'):<14} "
              f"{', '.join(ag.pre_carregar) or '-'}")
        if alvo.exists() and MARCA_AGENTE not in vault.ler(alvo):
            avisos.append(f"agents/{slug}.md existe e não veio do vault; não sobrescrevi.")
            continue
        if not alvo.exists() or alvo.read_bytes() != dados:
            diferencas += 1
            mudancas.append(f"agents/{slug}.md " + ("criado" if not alvo.exists() else "atualizado"))
            if gravar:
                alvo.parent.mkdir(parents=True, exist_ok=True)
                alvo.write_bytes(dados)
        if not home.is_dir():
            diferencas += 1
            mudancas.append(f"pasta pessoal {slug} criada")
            if gravar:
                home.mkdir(parents=True, exist_ok=True)
    if raiz_ag.is_dir():
        for arq in sorted(raiz_ag.glob("*.md")):
            if arq.stem not in agentes and MARCA_AGENTE in vault.ler(arq):
                diferencas += 1
                mudancas.append(f"agents/{arq.name} removido")
                if gravar:
                    arq.unlink()

    for m in mudancas:
        print(f"  {'-> ' if gravar else '?? '}{m}")
    return diferencas, 0, avisos


def descricoes(agentes: dict[str, Agente]) -> dict[str, str]:
    return {s: a.descricao for s, a in agentes.items()}
