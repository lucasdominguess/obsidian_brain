#!/usr/bin/env python3
"""Trava do time no Claude Code: hook PreToolUse que barra git e escrita fora do que a ficha do agente permite.

O publicador copia este arquivo para <claude>/hooks/vault/trava.py e o liga no frontmatter de cada agente:
  trava.py --agente <slug> --git <nenhum|leitura|commit> --escrita <livre|restrita> --home <pasta pessoal>

Só vale para as chamadas do próprio agente. Quando o Phoenix A é a sessão principal (settings "agent"), o hook dele
roda também nas chamadas dos subagentes, junto com o hook de cada um; o campo agent_type da entrada diz quem chamou.
Sem agent_type, a chamada é da sessão principal, e a trava vale se este agente for ela.

Recebe a chamada da ferramenta em JSON pela entrada padrão. Bloqueia com código 2 e o motivo na saída de erro
(o Claude Code devolve o motivo ao agente). Sem dependências; não importa nada do vault.

  --git nenhum     nenhum comando git
  --git leitura    só consulta (status, diff, log, show, blame...); nada que mude branch, índice, histórico ou config
  --git commit     tudo, menos: push, pull, merge, rebase, reset --hard, --force, --no-verify, commit -n/-a/--amend,
                   add -A/./-u, apagar ou mover branch, reescrever histórico, mexer em config ou em core.hooksPath
  --escrita restrita  Write/Edit só em: pasta com segmento plans/ e a pasta pessoal (--home).
                      No terminal, bloqueia comandos que gravam (rm, mv, cp, mkdir, tee, sed -i, Set-Content,
                      Out-File, redirecionamento > ...) fora desses lugares e instalação de pacote.

Diagnóstico: com a variável TRAVA_LOG=<arquivo>, cada chamada recebida é registrada nesse arquivo.

A leitura de comando de terminal é heurística: barra os casos comuns, não um agente decidido a contornar
(python -c, por exemplo, passa). A regra de verdade está nas instruções; a trava pega o descuido.
"""
from __future__ import annotations

import argparse
import json
import ntpath
import os
import re
import shlex
import sys

FERRAMENTAS_ESCRITA = {"Write": "file_path", "Edit": "file_path", "MultiEdit": "file_path",
                       "NotebookEdit": "notebook_path"}
FERRAMENTAS_TERMINAL = {"Bash", "PowerShell"}

SEPARADORES = {";", "&&", "||", "|", "&", "|&", "(", ")", ";;", "{", "}"}
REDIRECIONA = {">", ">>", ">|", "&>", "&>>", "1>", "2>", "1>>", "2>>", "*>", "*>>"}
DESCARTE = {"/dev/null", "nul", "$null", "nul:"}
ABRE_SUBCOMANDO = {"-c", "-lc", "-ic", "-command", "/c", "/k", "eval", "iex", "invoke-expression"}
PREFIXOS = {"sudo", "env", "time", "nohup", "command", "exec", "nice", "xargs", "builtin", "call", "start",
            "invoke-expression", "iex"}

GIT_OPCOES_COM_VALOR = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--config-env"}
GIT_LEITURA = {"status", "diff", "log", "show", "blame", "annotate", "rev-parse", "ls-files", "ls-tree", "grep",
               "check-ignore", "check-attr", "describe", "shortlog", "cat-file", "merge-base", "rev-list",
               "name-rev", "whatchanged", "for-each-ref", "show-ref", "count-objects", "help", "version", "var",
               "ls-remote", "show-branch", "range-diff", "diff-tree", "diff-files", "diff-index", "cherry",
               "verify-commit", "verify-tag", "fsck", "branch", "stash", "remote", "config", "tag", "worktree",
               "notes", "reflog", "symbolic-ref", "--version", "--help"}
GIT_PROIBIDO_COMMIT = {"push", "pull", "merge", "rebase", "filter-branch", "filter-repo", "replace", "update-ref",
                       "cherry-pick", "am", "gc", "prune", "clean", "fetch"}
INSTALA = {
    "npm": {"install", "i", "add", "ci", "uninstall", "remove", "rm", "update", "up"},
    "pnpm": {"install", "i", "add", "remove", "rm", "update", "up"},
    "yarn": {"add", "install", "remove", "upgrade"},
    "pip": {"install", "uninstall"}, "pip3": {"install", "uninstall"}, "uv": {"pip", "add", "remove", "sync"},
    "composer": {"install", "require", "remove", "update", "upgrade"},
    "apt": {"install", "remove"}, "apt-get": {"install", "remove"}, "brew": {"install", "uninstall"},
    "choco": {"install", "uninstall"}, "winget": {"install", "uninstall"}, "scoop": {"install", "uninstall"},
    "gem": {"install", "uninstall"}, "cargo": {"install", "add"}, "go": {"install", "get"},
    "dotnet": {"add", "tool"}, "npx": set(),
}
GRAVA = {"rm", "rmdir", "del", "erase", "rd", "mv", "move", "cp", "copy", "xcopy", "robocopy", "touch", "mkdir",
         "md", "tee", "truncate", "dd", "ln", "chmod", "chown", "install", "unlink", "shred", "ren", "rename",
         "set-content", "add-content", "out-file", "remove-item", "new-item", "move-item", "copy-item",
         "rename-item", "clear-content", "set-item", "ni", "ri", "mi", "cpi", "rni", "sc", "ac", "clc",
         "export-csv", "tee-object"}


class Bloqueio(Exception):
    pass


# --- leitura do comando ----------------------------------------------------------------------------------

def _tokens(cmd: str) -> list[str]:
    cmd = cmd.replace("`", " ; ").replace("\r", "\n").replace("\n", " ; ").replace("$(", " ( ")
    lx = shlex.shlex(cmd, posix=True, punctuation_chars=True)
    lx.whitespace_split = True
    lx.escape = ""
    lx.commenters = ""
    try:
        return list(lx)
    except ValueError:  # aspas sem fechar: cai para separação simples
        return cmd.split()


def segmentos(cmd: str, profundidade: int = 0) -> list[list[str]]:
    """Comandos simples de uma linha de terminal, inclusive os de bash -c "..." e powershell -Command "..."."""
    atual: list[str] = []
    out: list[list[str]] = []
    for tok in _tokens(cmd):
        if tok in SEPARADORES or re.fullmatch(r"[;&|()]+", tok):
            if atual:
                out.append(atual)
            atual = []
            continue
        # Texto entre aspas só vira comando depois de bash -c, powershell -Command, cmd /c, eval...
        if profundidade < 3 and atual and atual[-1].lower() in ABRE_SUBCOMANDO and re.search(r"\s", tok):
            out.extend(segmentos(tok, profundidade + 1))
        atual.append(tok)
    if atual:
        out.append(atual)
    return out


def _nome(exe: str) -> str:
    base = ntpath.basename(exe.replace("/", "\\")).lower()
    return re.sub(r"\.(exe|cmd|bat|ps1)$", "", base)


def _sem_prefixo(seg: list[str]) -> list[str]:
    i = 0
    while i < len(seg):
        t = seg[i]
        if re.fullmatch(r"[A-Za-z_]\w*=.*", t) or _nome(t) in PREFIXOS:
            i += 1
            continue
        if i > 0 and t.startswith("-") and _nome(seg[i - 1]) in PREFIXOS:
            i += 1
            continue
        break
    return seg[i:]


# --- caminhos --------------------------------------------------------------------------------------------

def _norm(caminho: str, cwd: str) -> str:
    c = os.path.expandvars(os.path.expanduser(caminho.strip("'\"")))
    if not os.path.isabs(c) and not re.match(r"^[A-Za-z]:", c):
        c = os.path.join(cwd or os.getcwd(), c)
    return os.path.normcase(os.path.normpath(c))


def _dentro(caminho: str, raiz: str) -> bool:
    try:
        return os.path.commonpath([caminho, raiz]) == raiz
    except ValueError:
        return False


def permitido(caminho: str, cwd: str, home: str | None) -> bool:
    c = _norm(caminho, cwd)
    if "plans" in re.split(r"[\\/]+", c):
        return True
    return bool(home) and _dentro(c, _norm(home, cwd))


# --- regras ----------------------------------------------------------------------------------------------

def checar_git(seg: list[str], nivel: str) -> None:
    i = 1
    globais: list[str] = []
    while i < len(seg) and seg[i].startswith("-") and seg[i] not in ("--version", "--help"):
        globais.append(seg[i])
        if seg[i] in GIT_OPCOES_COM_VALOR and i + 1 < len(seg):
            globais.append(seg[i + 1])
            i += 1
        i += 1
    sub = seg[i] if i < len(seg) else ""
    args = seg[i + 1:]
    linha = " ".join(seg)

    if nivel == "nenhum":
        raise Bloqueio(f"sua função não usa git ({linha})")
    if any("hookspath" in g.lower() for g in globais):
        raise Bloqueio("mudar core.hooksPath desliga os hooks do projeto")
    if "--no-verify" in args:
        raise Bloqueio("--no-verify pula os hooks do projeto")

    if nivel == "leitura":
        if sub not in GIT_LEITURA:
            raise Bloqueio(f"git {sub or '(sem subcomando)'} muda o repositório; sua função é só leitura")
        if any(a.startswith("--output") for a in args):
            raise Bloqueio("--output grava arquivo; sua função é só leitura")
        _leitura_detalhe(sub, args)
        return

    # commit
    if sub in GIT_PROIBIDO_COMMIT:
        raise Bloqueio(f"git {sub} é do usuário (o time nunca faz push, pull, merge, rebase nem reescreve histórico)")
    flags = [a for a in args if a.startswith("-")]
    if any(a in ("--force", "-f", "--force-with-lease") or a.startswith("--force") for a in flags) and sub in (
            "branch", "checkout", "switch", "tag", "reset", "worktree", "update-ref"):
        raise Bloqueio(f"git {sub} --force")
    if sub == "reset" and any(a in ("--hard", "--merge", "--keep") for a in args):
        raise Bloqueio("git reset --hard apaga trabalho")
    if sub == "branch" and any(a in ("-d", "-D", "--delete", "-m", "-M", "--move", "-c", "-C", "--copy")
                               for a in args):
        raise Bloqueio("apagar, mover ou copiar branch é do usuário")
    if sub == "add" and any(a in ("-A", "--all", ".", "*", ":/", "-u", "--update", "--no-ignore-removal")
                            for a in args):
        raise Bloqueio("git add só com o caminho dos arquivos que você tocou (nunca -A, -u ou .)")
    if sub == "commit":
        curtas = "".join(a[1:] for a in flags if not a.startswith("--"))
        if "--amend" in args:
            raise Bloqueio("--amend reescreve histórico")
        if "--all" in args or "a" in curtas:
            raise Bloqueio("commit -a pega arquivos que você não tocou; use git add <caminho>")
        if "n" in curtas:
            raise Bloqueio("commit -n pula os hooks do projeto")
    if sub == "stash" and args[:1] and args[0] in ("drop", "clear"):
        raise Bloqueio("git stash drop/clear apaga trabalho")
    if sub == "reflog" and args[:1] and args[0] in ("expire", "delete"):
        raise Bloqueio("git reflog expire/delete")
    if sub == "config" and not _config_leitura(args):
        raise Bloqueio("git config só para consulta")


def _config_leitura(args: list[str]) -> bool:
    leitura = {"--get", "--get-all", "--get-regexp", "--list", "-l", "--show-origin", "--show-scope", "get", "list"}
    if any(a in leitura for a in args):
        return True
    return len([a for a in args if not a.startswith("-")]) <= 1


def _leitura_detalhe(sub: str, args: list[str]) -> None:
    pos = [a for a in args if not a.startswith("-")]
    if sub == "branch":
        proibidas = {"-d", "-D", "--delete", "-m", "-M", "--move", "-c", "-C", "--copy", "-f", "--force",
                     "-u", "--set-upstream-to", "--unset-upstream", "--edit-description", "-t", "--track"}
        lista = {"--list", "-l", "--contains", "--no-contains", "--merged", "--no-merged", "--points-at"}
        if any(a in proibidas or a.split("=")[0] in proibidas for a in args) or (
                pos and not any(a.split("=")[0] in lista for a in args)):
            raise Bloqueio("git branch só para listar; sua função é só leitura")
    elif sub == "stash" and pos[:1] not in (["list"], ["show"]):  # git stash sozinho guarda (muda a árvore)
        raise Bloqueio("git stash só list/show; sua função é só leitura")
    elif sub == "remote" and pos[:1] not in ([], ["show"], ["get-url"]):
        raise Bloqueio("git remote só para consulta")
    elif sub == "config" and not _config_leitura(args):
        raise Bloqueio("git config só para consulta")
    elif sub == "tag" and pos and not any(a in ("-l", "--list", "--contains", "--points-at", "--merged")
                                          or a.startswith("-n") for a in args):
        raise Bloqueio("git tag só para listar")
    elif sub in ("worktree", "notes") and pos[:1] not in ([], ["list"], ["show"]):
        raise Bloqueio(f"git {sub} só para consulta")
    elif sub == "reflog" and pos[:1] and pos[0] in ("expire", "delete"):
        raise Bloqueio("git reflog expire/delete")
    elif sub == "symbolic-ref" and len(pos) > 1:
        raise Bloqueio("git symbolic-ref só para consulta")


def checar_escrita_terminal(seg: list[str], cwd: str, home: str | None) -> None:
    exe = _nome(seg[0])
    args = seg[1:]
    pos = [a for a in args if not a.startswith("-") and a not in REDIRECIONA]
    if exe in INSTALA and (not INSTALA[exe] or (pos[:1] and pos[0].lower() in INSTALA[exe])):
        raise Bloqueio(f"{exe} {' '.join(pos[:1])} instala ou remove pacote; sua função não altera o ambiente")
    if exe in ("python", "python3", "py") and "-m" in args:
        i = args.index("-m")
        if args[i + 1:i + 3][:1] == ["pip"] and set(args[i + 2:i + 3]) & {"install", "uninstall"}:
            raise Bloqueio("pip install altera o ambiente")
    if exe in ("sed", "perl") and any(a == "-i" or a.startswith("-i") and exe == "sed" or a == "--in-place"
                                      or (exe == "perl" and a.startswith("-") and "i" in a[1:]) for a in args):
        raise Bloqueio(f"{exe} -i edita arquivo; sua função não edita o projeto")
    if exe in GRAVA:
        alvos = _alvos(exe, args, pos)
        fora = [a for a in alvos if not permitido(a, cwd, home)]
        if fora or not alvos:
            raise Bloqueio(f"{exe} grava ou apaga fora de plans/ e da sua pasta pessoal ({' '.join(fora) or exe}); "
                           f"para gravar o seu arquivo, use a ferramenta Write")
    if exe in ("curl", "wget", "invoke-webrequest", "iwr", "invoke-restmethod", "irm"):
        for i, a in enumerate(args):
            if a in ("-o", "--output", "-O", "--output-document") or a.lower() == "-outfile":
                alvo = args[i + 1] if i + 1 < len(args) else ""
                if a == "-O" and exe == "curl":
                    raise Bloqueio("curl -O grava na pasta atual; use -o com caminho na sua pasta pessoal")
                if not alvo or not permitido(alvo, cwd, home):
                    raise Bloqueio(f"download para fora da sua pasta pessoal ({alvo})")


def _alvos(exe: str, args: list[str], pos: list[str]) -> list[str]:
    """Caminhos que o comando grava ou apaga."""
    if exe in ("cp", "copy", "xcopy", "robocopy"):
        return pos[-1:] if len(pos) > 1 else pos
    if "-" in exe or exe in ("ni", "ri", "mi", "cpi", "rni", "sc", "ac", "clc"):  # cmdlet do PowerShell
        nomeados = [args[i + 1] for i, a in enumerate(args[:-1])
                    if a.lower() in ("-path", "-filepath", "-literalpath", "-destination")]
        return nomeados or pos[:1]
    return pos


def checar_redirecionamentos(tokens: list[str], cwd: str, home: str | None) -> None:
    for i, t in enumerate(tokens):
        if t in REDIRECIONA or (t.endswith(">") and set(t) <= set("0123456789&*>|")) or t == ">&":
            alvo = tokens[i + 1] if i + 1 < len(tokens) else ""
            if t == ">&" and re.fullmatch(r"\d", alvo):
                continue
            if re.fullmatch(r"&\d", alvo) or alvo.lower() in DESCARTE:
                continue
            if not alvo or not permitido(alvo, cwd, home):
                raise Bloqueio(f"redirecionamento grava em {alvo or '?'}, fora de plans/ e da sua pasta pessoal")


def avaliar(chamada: dict, git: str, escrita: str, home: str | None, agente: str | None = None) -> None:
    if agente and chamada.get("agent_type") not in (None, "", agente):
        return  # chamada de outro agente: a trava dele decide
    ferramenta = chamada.get("tool_name") or ""
    entrada = chamada.get("tool_input") or {}
    cwd = chamada.get("cwd") or os.getcwd()

    if ferramenta in FERRAMENTAS_ESCRITA:
        if escrita == "restrita":
            alvo = entrada.get(FERRAMENTAS_ESCRITA[ferramenta]) or ""
            if not alvo or not permitido(alvo, cwd, home):
                raise Bloqueio(f"{ferramenta} em {alvo or '?'}: você só grava em plans/ do projeto e na sua pasta "
                               f"pessoal ({home or 'não definida'})")
        return

    if ferramenta in FERRAMENTAS_TERMINAL:
        cmd = entrada.get("command") or ""
        if escrita == "restrita":
            checar_redirecionamentos(_tokens(cmd), cwd, home)
        for seg in segmentos(cmd):
            seg = _sem_prefixo(seg)
            if not seg:
                continue
            if _nome(seg[0]) == "git":
                checar_git(seg, git)
            elif escrita == "restrita":
                checar_escrita_terminal(seg, cwd, home)


def _erro(msg: str) -> None:
    # O Claude Code lê a saída de erro como UTF-8; no Windows o padrão do Python é cp1252.
    sys.stderr.buffer.write(msg.encode("utf-8"))
    sys.stderr.flush()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--git", choices=("nenhum", "leitura", "commit"), required=True)
    ap.add_argument("--escrita", choices=("livre", "restrita"), required=True)
    ap.add_argument("--home")
    ap.add_argument("--agente", help="slug do agente dono desta trava")
    args = ap.parse_args()
    try:
        bruto = sys.stdin.buffer.read().decode("utf-8", errors="replace")
        chamada = json.loads(bruto) if bruto.strip() else {}
        if os.environ.get("TRAVA_LOG"):  # diagnóstico: registra o que o Claude Code mandou
            with open(os.environ["TRAVA_LOG"], "a", encoding="utf-8") as log:
                log.write(json.dumps({"argv": sys.argv[1:], "chamada": chamada}, ensure_ascii=False) + "\n")
        avaliar(chamada, args.git, args.escrita, args.home, args.agente)
    except Bloqueio as e:
        _erro(f"Bloqueado pela trava do time: {e}. Se a tarefa precisa disso, não contorne: pare e "
              f"devolva a quem delegou, com o motivo.\n")
        return 2
    except Exception as e:  # falha da própria trava: bloqueia, para não deixar passar sem checar
        _erro(f"Trava do time falhou ({type(e).__name__}: {e}); comando não verificado foi barrado. "
              f"Avise o usuário.\n")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
