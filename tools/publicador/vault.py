"""Leitura e validação do vault: a parte comum a todos os destinos.

Nada aqui conhece uma ferramenta. Cada destino (openbot.py, claude.py...) recebe Skill e Agente prontos e
decide só o formato e o lugar onde gravar.

Fonte:
  Agentes/_comum.md               regras do time (entram nos agentes com regras_do_time: true)
  Agentes/<slug>/agente.md        ficha no frontmatter (nome, descricao, skills, regras_do_time) + instruções
  Agentes/<slug>/*.local.md       dados pessoais anexados às instruções (fora do git; modelo em *.example.md)
  Skills/<grupo>/<skill>/SKILL.md skill no formato Agent Skills (name, description) + anexos na mesma pasta

Trecho que vale só para alguns destinos fica entre marcadores, cada um sozinho na linha:
  <!-- so:openbot -->      (ou <!-- so:openbot,claude -->)
  ...
  <!-- /so -->
Os marcadores somem da saída; o trecho fica só nos destinos listados.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

VAULT = Path(__file__).resolve().parents[2]
AGENTES = VAULT / "Agentes"
SKILLS = VAULT / "Skills"
DESTINOS_DIR = VAULT / "Destinos"
COMUM = AGENTES / "_comum.md"

DESTINOS = ("openbot", "claude")
LIMITE_DESCRICAO_SKILL = 1024          # padrão Agent Skills
EXTENSOES_TEXTO = (".md", ".py")       # normalizadas para LF ao publicar
IGNORAR = ("__pycache__",)

_ABRE = re.compile(r"^<!--\s*so:\s*([\w\s,-]+?)\s*-->\s*$")
_FECHA = re.compile(r"^<!--\s*/so\s*-->\s*$")
_REF = re.compile(r"`([\w.-]+/[^`\s<>*]+\.\w+)`")


class ErroVault(Exception):
    pass


def ler(p: Path) -> str:
    return p.read_text(encoding="utf-8").replace("\r\n", "\n")


def rel(p: Path) -> str:
    return p.relative_to(VAULT).as_posix()


# --- frontmatter: subconjunto de YAML que o Obsidian grava (escalar, lista em bloco ou [a, b]) ---------------

def _aspas_duplas(s: str) -> str:
    out, i = [], 0
    while i < len(s):
        if s[i] == "\\" and i + 1 < len(s):
            out.append({"n": "\n", "t": "\t", "\\": "\\", '"': '"'}.get(s[i + 1], "\\" + s[i + 1]))
            i += 2
        else:
            out.append(s[i])
            i += 1
    return "".join(out)


def _escalar(v: str):
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] == '"':
        return _aspas_duplas(v[1:-1])
    if len(v) >= 2 and v[0] == v[-1] == "'":
        return v[1:-1].replace("''", "'")
    if v.startswith("[") and v.endswith("]"):
        return [_escalar(x) for x in v[1:-1].split(",") if x.strip()]
    return {"true": True, "false": False, "null": None, "~": None}.get(v.lower(), v)


def separar_frontmatter(txt: str) -> tuple[dict, str]:
    """Devolve (campos, corpo). Sem frontmatter, ({}, txt)."""
    if not txt.startswith("---\n"):
        return {}, txt
    fim = txt.find("\n---\n", 4)
    if fim < 0:
        return {}, txt
    campos: dict = {}
    chave = None
    for linha in txt[4:fim].split("\n"):
        item = re.match(r"^\s*-\s+(.*)$", linha)
        if item and chave is not None:
            if not isinstance(campos.get(chave), list):
                campos[chave] = []
            campos[chave].append(_escalar(item.group(1)))
            continue
        if linha[:1] in (" ", "\t", "#") or ":" not in linha:
            continue
        k, v = linha.split(":", 1)
        chave = k.strip()
        campos[chave] = _escalar(v) if v.strip() else None
    return campos, txt[fim + 5:].lstrip("\n")


def yaml_str(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


# --- trechos por destino --------------------------------------------------------------------------------

def filtrar_destino(txt: str, destino: str, origem: str = "") -> str:
    saida: list[str] = []
    dentro: set[str] | None = None
    for n, linha in enumerate(txt.split("\n"), 1):
        abre = _ABRE.match(linha)
        if abre:
            if dentro is not None:
                raise ErroVault(f"{origem}:{n}: marcador so: aberto dentro de outro")
            dentro = {d.strip() for d in abre.group(1).split(",") if d.strip()}
            desconhecidos = dentro - set(DESTINOS)
            if desconhecidos:
                raise ErroVault(f"{origem}:{n}: destino desconhecido em so: {', '.join(sorted(desconhecidos))}")
            continue
        if _FECHA.match(linha):
            if dentro is None:
                raise ErroVault(f"{origem}:{n}: <!-- /so --> sem abertura")
            dentro = None
            continue
        if dentro is None or destino in dentro:
            saida.append(linha)
    if dentro is not None:
        raise ErroVault(f"{origem}: marcador so: sem <!-- /so -->")
    return "\n".join(saida)


# --- skills e agentes -----------------------------------------------------------------------------------

@dataclass
class Skill:
    nome: str
    pasta: Path
    campos: dict
    corpo: str

    @property
    def descricao(self) -> str:
        return self.campos.get("description") or ""

    def corpo_para(self, destino: str) -> str:
        return filtrar_destino(self.corpo, destino, rel(self.pasta / "SKILL.md"))

    def anexos(self) -> dict[str, bytes]:
        """Arquivos da pasta da skill, exceto o SKILL.md: {caminho relativo: conteúdo}."""
        arquivos: dict[str, bytes] = {}
        for p in sorted(self.pasta.rglob("*")):
            r = p.relative_to(self.pasta)
            if (not p.is_file() or r.as_posix() == "SKILL.md"
                    or any(parte.startswith(".") or parte in IGNORAR for parte in r.parts)):
                continue
            arquivos[r.as_posix()] = ler(p).encode("utf-8") if p.suffix in EXTENSOES_TEXTO else p.read_bytes()
        return arquivos


@dataclass
class Agente:
    slug: str
    pasta: Path
    campos: dict
    corpo: str
    locais: list[Path] = field(default_factory=list)

    @property
    def nome(self) -> str:
        return self.campos.get("nome") or self.slug

    @property
    def descricao(self) -> str:
        return self.campos.get("descricao") or ""

    @property
    def skills(self) -> list[str]:
        return list(self.campos.get("skills") or [])

    @property
    def regras_do_time(self) -> bool:
        return self.campos.get("regras_do_time", True) is not False

    def faltando_local(self) -> list[str]:
        """Modelos *.example.md sem o *.local.md preenchido ao lado."""
        return [m.name.replace(".example.md", ".local.md") for m in sorted(self.pasta.glob("*.example.md"))
                if not m.with_name(m.name.replace(".example.md", ".local.md")).exists()]

    def instrucoes_para(self, destino: str, comum: str | None) -> str:
        """Instruções completas: corpo + *.local.md + regras do time, já filtradas para o destino."""
        partes = [filtrar_destino(self.corpo, destino, rel(self.pasta / "agente.md")).rstrip()]
        for local in self.locais:
            partes.append(filtrar_destino(separar_frontmatter(ler(local))[1], destino, rel(local)).rstrip())
        if self.regras_do_time and comum is not None:
            partes.append("---\n\n" + filtrar_destino(comum, destino, rel(COMUM)).rstrip())
        return "\n\n".join(partes)


def carregar_skills() -> dict[str, Skill]:
    skills: dict[str, Skill] = {}
    for arq in sorted(SKILLS.glob("*/*/SKILL.md")):
        campos, corpo = separar_frontmatter(ler(arq))
        nome = arq.parent.name
        if nome in skills:
            raise ErroVault(f"skill {nome} existe em dois grupos: {rel(skills[nome].pasta)} e {rel(arq.parent)}")
        skills[nome] = Skill(nome, arq.parent, campos, corpo)
    return skills


def carregar_agentes() -> dict[str, Agente]:
    agentes: dict[str, Agente] = {}
    for arq in sorted(AGENTES.glob("*/agente.md")):
        campos, corpo = separar_frontmatter(ler(arq))
        agentes[arq.parent.name] = Agente(arq.parent.name, arq.parent, campos, corpo,
                                          sorted(arq.parent.glob("*.local.md")))
    return agentes


def carregar_comum() -> str:
    return separar_frontmatter(ler(COMUM))[1]


def validar(skills: dict[str, Skill], agentes: dict[str, Agente], comum: str) -> tuple[list[str], list[str]]:
    """Devolve (erros, avisos). Erro impede publicar."""
    erros: list[str] = []
    avisos: list[str] = []
    usadas = {s for a in agentes.values() for s in a.skills}

    for s in skills.values():
        onde = rel(s.pasta / "SKILL.md")
        nome = s.campos.get("name")
        if nome and nome != s.nome:
            erros.append(f"{onde}: name '{nome}' difere da pasta '{s.nome}'")
        if not s.descricao:
            (erros if s.nome in usadas else avisos).append(
                f"{onde}: sem 'description' no frontmatter" + ("" if s.nome in usadas else "; não pode ser publicada"))
        elif len(s.descricao) > LIMITE_DESCRICAO_SKILL:
            erros.append(f"{onde}: description com {len(s.descricao)} caracteres (máx. {LIMITE_DESCRICAO_SKILL})")
        for ref in sorted(set(_REF.findall(s.corpo))):
            primeira = ref.split("/", 1)[0]
            if (s.pasta / primeira).is_dir() and not (s.pasta / ref).exists():
                erros.append(f"{onde}: cita `{ref}`, que não existe na pasta da skill")
        for d in DESTINOS:
            try:
                s.corpo_para(d)
            except ErroVault as e:
                erros.append(str(e))

    for a in agentes.values():
        onde = rel(a.pasta / "agente.md")
        for campo in ("nome", "descricao"):
            if not a.campos.get(campo):
                erros.append(f"{onde}: falta '{campo}' no frontmatter")
        for nome in a.skills:
            if nome not in skills:
                erros.append(f"{onde}: skill '{nome}' não existe em Skills/")
        for d in DESTINOS:
            try:
                a.instrucoes_para(d, comum)
            except ErroVault as e:
                erros.append(str(e))
    return erros, avisos
