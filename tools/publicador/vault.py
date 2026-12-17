"""Leitura e validação do vault: a parte comum a todos os destinos.

Nada aqui conhece uma ferramenta. Cada destino (openbot.py, claude.py...) recebe Skill e Agente prontos e
decide só o formato e o lugar onde gravar.

Fonte:
  Agentes/_comum.md               regras do time (entram nos agentes com regras_do_time: true)
  Agentes/<slug>/agente.md        ficha no frontmatter + instruções (campos em CAMPOS_FICHA)
  Agentes/<slug>/*.local.md       dados pessoais anexados às instruções (fora do git; modelo em *.example.md)
  Skills/<grupo>/<skill>/SKILL.md skill no formato Agent Skills (name, description) + anexos na mesma pasta

Trecho que vale só para alguns destinos fica entre marcadores, cada um sozinho na linha:
  <!-- so:openbot -->      (ou <!-- so:openbot,claude -->)
  ...
  <!-- /so -->
Os marcadores somem da saída; o trecho fica só nos destinos listados.

Caminhos que dependem de onde o destino instala as coisas viram marcas, trocadas na publicação:
  {{SKILL_DIR}}           pasta desta skill (só dentro de uma skill)
  {{SKILL_DIR:<skill>}}   pasta de outra skill (em agente: só de skill dele; em skill: de skill que vai junto)
  {{AGENT_HOME}}          pasta pessoal do agente (só nas instruções de agente)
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
EXTENSOES_TEXTO = (".md", ".py", ".template")  # normalizadas para LF ao publicar
IGNORAR = ("__pycache__",)

_ABRE = re.compile(r"^<!--\s*so:\s*([\w\s,-]+?)\s*-->\s*$")
_FECHA = re.compile(r"^<!--\s*/so\s*-->\s*$")
_REF = re.compile(r"`([\w.-]+/[^`\s<>*]+\.\w+)`")
_MARCA = re.compile(r"\{\{(SKILL_DIR|AGENT_HOME)(?::([\w.-]+))?\}\}")
_MARCA_SOLTA = re.compile(r"\{\{\s*(?:SKILL_DIR|AGENT_HOME)[^}]*\}\}")

# Ficha: o que cada agente pode fazer, dito sem nome de ferramenta. Cada destino traduz.
GIT = ("nenhum", "leitura", "commit")
REPORTA_A = ("phoenix-a", "usuario")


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


# --- marcas de caminho -----------------------------------------------------------------------------------

def marcas(txt: str) -> list[tuple[str, str | None]]:
    """[(nome, argumento)] de cada {{SKILL_DIR...}} / {{AGENT_HOME}} do texto."""
    return [(m.group(1), m.group(2)) for m in _MARCA.finditer(txt)]


def marcas_malformadas(txt: str) -> list[str]:
    return [m.group(0) for m in _MARCA_SOLTA.finditer(txt) if not _MARCA.fullmatch(m.group(0))]


def resolver(txt: str, pasta_skill, home: str | None = None, propria: str | None = None) -> str:
    """Troca as marcas. pasta_skill(nome) -> caminho; propria = skill dona do texto (para {{SKILL_DIR}})."""
    def troca(m: re.Match) -> str:
        if m.group(1) == "AGENT_HOME":
            if home is None:
                raise ErroVault(f"{m.group(0)} fora das instruções de um agente")
            return home
        alvo = m.group(2) or propria
        if alvo is None:
            raise ErroVault(f"{m.group(0)} sem nome de skill fora de uma skill")
        return pasta_skill(alvo)
    return _MARCA.sub(troca, txt)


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

    def corpo_para(self, destino: str, pasta_skill=None) -> str:
        corpo = filtrar_destino(self.corpo, destino, rel(self.pasta / "SKILL.md"))
        return resolver(corpo, pasta_skill, propria=self.nome) if pasta_skill else corpo

    def textos(self) -> dict[str, str]:
        """SKILL.md (corpo) e anexos de texto, para validar marcas."""
        out = {"SKILL.md": self.corpo}
        for p in self._arquivos():
            if p.suffix in EXTENSOES_TEXTO:
                out[p.relative_to(self.pasta).as_posix()] = ler(p)
        return out

    def _arquivos(self) -> list[Path]:
        out = []
        for p in sorted(self.pasta.rglob("*")):
            r = p.relative_to(self.pasta)
            if (p.is_file() and r.as_posix() != "SKILL.md"
                    and not any(parte.startswith(".") or parte in IGNORAR for parte in r.parts)):
                out.append(p)
        return out

    def anexos(self, pasta_skill=None) -> dict[str, bytes]:
        """Arquivos da pasta da skill, exceto o SKILL.md: {caminho relativo: conteúdo}. Texto vai com LF e, se
        pasta_skill vier, com as marcas trocadas."""
        arquivos: dict[str, bytes] = {}
        for p in self._arquivos():
            r = p.relative_to(self.pasta).as_posix()
            if p.suffix in EXTENSOES_TEXTO:
                txt = ler(p)
                if pasta_skill:
                    txt = resolver(txt, pasta_skill, propria=self.nome)
                arquivos[r] = txt.encode("utf-8")
            else:
                arquivos[r] = p.read_bytes()
        return arquivos

    def referencias(self) -> set[str]:
        """Outras skills citadas por {{SKILL_DIR:<skill>}}."""
        return {arg for txt in self.textos().values() for nome, arg in marcas(txt)
                if nome == "SKILL_DIR" and arg and arg != self.nome}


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

    @property
    def pre_carregar(self) -> list[str]:
        return list(self.campos.get("pre_carregar") or [])

    @property
    def edita_projeto(self) -> bool:
        """False: só grava em plans/ do projeto e na pasta pessoal."""
        return self.campos.get("edita_projeto") is True

    @property
    def delega(self) -> bool:
        return self.campos.get("delega") is True

    @property
    def git(self) -> str:
        return self.campos.get("git") or "nenhum"

    @property
    def reporta_a(self) -> str:
        """A quem devolve quando está bloqueado ou sem instruções: phoenix-a ou usuario."""
        return self.campos.get("reporta_a") or "usuario"

    def faltando_local(self) -> list[str]:
        """Modelos *.example.md sem o *.local.md preenchido ao lado."""
        return [m.name.replace(".example.md", ".local.md") for m in sorted(self.pasta.glob("*.example.md"))
                if not m.with_name(m.name.replace(".example.md", ".local.md")).exists()]

    def textos(self, comum: str | None = None) -> dict[str, str]:
        out = {rel(self.pasta / "agente.md"): self.corpo}
        for local in self.locais:
            out[rel(local)] = separar_frontmatter(ler(local))[1]
        if self.regras_do_time and comum is not None:
            out[rel(COMUM)] = comum
        return out

    def instrucoes_para(self, destino: str, comum: str | None, pasta_skill=None, home: str | None = None) -> str:
        """Instruções completas: corpo + *.local.md + regras do time, filtradas para o destino e, se pasta_skill
        vier, com as marcas de caminho trocadas."""
        partes = [filtrar_destino(txt, destino, origem).rstrip() for origem, txt in self.textos(comum).items()]
        if self.regras_do_time and comum is not None:
            partes[-1] = "---\n\n" + partes[-1]
        txt = "\n\n".join(partes)
        return resolver(txt, pasta_skill, home=home) if pasta_skill else txt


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

        for arq, txt in s.textos().items():
            for m in marcas_malformadas(txt):
                erros.append(f"{onde}: marca malformada {m} em {arq}")
            for nome, arg in marcas(txt):
                if nome == "AGENT_HOME":
                    erros.append(f"{onde}: {{{{AGENT_HOME}}}} em {arq}; skill fala em 'sua pasta pessoal' e o "
                                 f"caminho fica nas instruções do agente")
                elif arg and arg not in skills:
                    erros.append(f"{onde}: {{{{SKILL_DIR:{arg}}}}} em {arq}, skill que não existe")

    delegados = [a.slug for a in agentes.values() if a.delega]
    if len(delegados) > 1:
        erros.append(f"mais de um agente com delega: true ({', '.join(delegados)})")
    for a in agentes.values():
        onde = rel(a.pasta / "agente.md")
        for campo in ("nome", "descricao", "git", "reporta_a"):
            if not a.campos.get(campo):
                erros.append(f"{onde}: falta '{campo}' no frontmatter")
        for campo in ("edita_projeto", "delega"):
            if not isinstance(a.campos.get(campo), bool):
                erros.append(f"{onde}: '{campo}' precisa ser true ou false")
        if a.campos.get("git") and a.git not in GIT:
            erros.append(f"{onde}: git '{a.git}' inválido (use {', '.join(GIT)})")
        if a.campos.get("reporta_a") and a.reporta_a not in REPORTA_A:
            erros.append(f"{onde}: reporta_a '{a.reporta_a}' inválido (use {', '.join(REPORTA_A)})")
        for nome in a.skills:
            if nome not in skills:
                erros.append(f"{onde}: skill '{nome}' não existe em Skills/")
            else:
                for ref in sorted(skills[nome].referencias() - set(a.skills)):
                    erros.append(f"{onde}: usa {nome}, que precisa de {ref} junto; ponha {ref} em skills")
        for nome in a.pre_carregar:
            if nome not in a.skills:
                erros.append(f"{onde}: pre_carregar '{nome}' não está em skills")
        for arq, txt in a.textos(comum).items():
            for m in marcas_malformadas(txt):
                erros.append(f"{onde}: marca malformada {m} em {arq}")
            for nome, arg in marcas(txt):
                if nome == "SKILL_DIR" and not arg:
                    erros.append(f"{onde}: {{{{SKILL_DIR}}}} sem nome de skill em {arq}; use {{{{SKILL_DIR:<skill>}}}}")
                elif nome == "SKILL_DIR" and arg not in a.skills:
                    erros.append(f"{onde}: {{{{SKILL_DIR:{arg}}}}} em {arq}, mas {arg} não está em skills")
        for d in DESTINOS:
            try:
                a.instrucoes_para(d, comum)
            except ErroVault as e:
                erros.append(str(e))
    return erros, avisos
