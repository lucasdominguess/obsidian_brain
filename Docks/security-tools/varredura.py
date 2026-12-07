#!/usr/bin/env python3
"""Varredura de segurança de apoio (skill-varredura-seguranca). Só leitura: nunca altera o repositório.

Comandos (todos aceitam --repo DIR; padrão: pasta atual):
  resumo                                   stack, estado do git, .gitignore e ferramentas disponíveis
  segredos [--modo arvore|diff|historico]  chaves, tokens, senhas, arquivos sensíveis, IPs públicos, e-mails, CPFs
  pontos-quentes [--modo arvore|diff]      trechos de código de risco para ler com atenção (triagem, não veredito)
  dependencias                             vulnerabilidades conhecidas nas dependências (osv-scanner, composer, npm)

Opções úteis:
  --base REF            no modo diff: compara a partir do ponto em que a branch saiu de REF (inclui o não commitado)
  --excluir GLOB        ignora caminhos (pode repetir), ex.: --excluir "docs/*"
  --max-commits N       no modo historico: limita aos N commits mais recentes
  --incluir-testes      em pontos-quentes: inclui pastas de teste (fora por padrão)

Valores encontrados saem sempre mascarados. Linha com "varredura:ignorar" ou "gitleaks:allow" é pulada.
Python 3.10+, sem dependências. "dependencias" consulta bases públicas de vulnerabilidades (osv.dev, Packagist,
npm) enviando só nome e versão dos pacotes.
"""
from __future__ import annotations

import argparse
import base64
import fnmatch
import ipaddress
import json
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

SEVERIDADES = ["crítica", "alta", "média", "baixa"]
BINARIOS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".bmp", ".tif", ".tiff", ".psd", ".pdf", ".zip",
            ".gz", ".tgz", ".bz2", ".xz", ".7z", ".rar", ".jar", ".war", ".exe", ".dll", ".so", ".dylib", ".bin",
            ".woff", ".woff2", ".ttf", ".otf", ".eot", ".mp3", ".mp4", ".mov", ".avi", ".wav", ".ogg", ".webm",
            ".class", ".pyc", ".o", ".a", ".lib", ".heic", ".avif"}
LOCKFILES = {"composer.lock", "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock", "Pipfile.lock",
             "Cargo.lock", "go.sum", "Gemfile.lock", "packages.lock.json", "bun.lockb", "uv.lock"}
PASTAS_TESTE = re.compile(r"(^|/)(tests?|__tests__|spec|specs|fixtures?|__mocks__|e2e)(/|$)", re.I)
PASTAS_GERADAS = re.compile(r"(^|/)(vendor|node_modules|dist|build|public/build|\.next|\.nuxt|coverage|"
                            r"bootstrap/cache|storage/framework|__pycache__|\.venv|venv)(/|$)")
IGNORAR_LINHA = re.compile(r"varredura:ignorar|gitleaks:allow")
# código de terceiros empacotado num arquivo só (plugin do Obsidian, chunk de bundler): só regras de formato exato
BUNDLES = re.compile(r"(^|/)\.obsidian/plugins/[^/]+/main\.js$|\.(min|bundle|chunk)\.(js|css)$|\.map$")
# em código-fonte, atribuição sem aspas é expressão (variável, chamada), não valor literal
EXT_CODIGO = {".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx", ".vue", ".svelte", ".php", ".py", ".rb", ".java", ".kt",
              ".go", ".cs", ".rs", ".swift", ".scala", ".dart", ".c", ".cpp", ".h"}
MAX_ARQUIVO = 2 * 1024 * 1024


# ---------------- utilidades ----------------

def falhar(msg: str) -> None:
    print(f"ERRO: {msg}", file=sys.stderr)
    raise SystemExit(2)


def git(repo: Path, *args: str, ok=(0,)) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True)
    if r.returncode not in ok:
        falhar(f"git {' '.join(args)}: {r.stderr.decode('utf-8', 'replace').strip()[:300]}")
    return r.stdout.decode("utf-8", "replace")


def checar_repo(repo: Path) -> Path:
    repo = repo.resolve()
    if not repo.is_dir():
        falhar(f"pasta não existe: {repo}")
    raiz = git(repo, "rev-parse", "--show-toplevel").strip()
    return Path(raiz)


def mascarar(v: str) -> str:
    v = v.strip()
    if "PRIVATE KEY" in v:
        return "-----BEGIN … PRIVATE KEY----- (bloco)"
    if len(v) <= 8:
        return v[:2] + "…"
    return f"{v[:4]}…({len(v)} caracteres)"


def excluido(caminho: str, globs: list[str]) -> bool:
    return any(fnmatch.fnmatch(caminho, g) or fnmatch.fnmatch(Path(caminho).name, g) for g in globs)


def texto_de(p: Path) -> str | None:
    try:
        if p.stat().st_size > MAX_ARQUIVO or p.suffix.lower() in BINARIOS:
            return None
        dados = p.read_bytes()
    except OSError:
        return None
    if b"\0" in dados[:8192]:
        return None
    return dados.decode("utf-8", "replace")


@dataclass
class Linha:
    caminho: str
    numero: int
    texto: str
    commit: str = ""


@dataclass
class Achado:
    severidade: str
    regra: str
    descricao: str
    caminho: str
    numero: int
    valor: str = ""
    commit: str = ""
    nota: str = ""
    commits: list[str] = field(default_factory=list)


# ---------------- fontes de linhas ----------------

def arquivos_da_arvore(repo: Path) -> list[str]:
    saida = git(repo, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    return sorted({c for c in saida.split("\0") if c and (repo / c).is_file()})


def linhas_arvore(repo: Path, globs: list[str]):
    for c in arquivos_da_arvore(repo):
        if excluido(c, globs) or PASTAS_GERADAS.search(c):
            continue
        txt = texto_de(repo / c)
        if txt is None:
            continue
        for i, t in enumerate(txt.splitlines(), 1):
            yield Linha(c, i, t)


def linhas_de_patch(texto: str, globs: list[str], com_commit: bool):
    commit, caminho, num = "", None, 0
    for l in texto.splitlines():
        if com_commit and l.startswith("@@commit "):
            commit = l[9:].strip()
            continue
        if l.startswith("+++ "):
            alvo = l[4:].strip()
            caminho = None if alvo == "/dev/null" else alvo[2:] if alvo.startswith("b/") else alvo
            if caminho and (excluido(caminho, globs) or PASTAS_GERADAS.search(caminho)
                            or Path(caminho).suffix.lower() in BINARIOS):
                caminho = None
            continue
        m = re.match(r"@@ -\S+ \+(\d+)(?:,\d+)? @@", l)
        if m:
            num = int(m.group(1))
            continue
        if caminho and l.startswith("+") and not l.startswith("+++"):
            yield Linha(caminho, num, l[1:], commit)
            num += 1


def linhas_diff(repo: Path, base: str, globs: list[str]):
    mb = git(repo, "merge-base", base, "HEAD").strip()
    patch = git(repo, "diff", "--unified=0", "--no-color", "--no-ext-diff", mb)
    yield from linhas_de_patch(patch, globs, False)
    novos = git(repo, "ls-files", "-z", "--others", "--exclude-standard").split("\0")
    for c in novos:
        if not c or excluido(c, globs) or PASTAS_GERADAS.search(c):
            continue
        txt = texto_de(repo / c)
        if txt is None:
            continue
        for i, t in enumerate(txt.splitlines(), 1):
            yield Linha(c, i, t, "não rastreado")


def linhas_historico(repo: Path, globs: list[str], max_commits: int | None):
    args = ["log", "-p", "--all", "--unified=0", "--no-color", "--no-ext-diff", "--format=@@commit %h"]
    if max_commits:
        args.insert(1, f"-n{max_commits}")
    yield from linhas_de_patch(git(repo, *args), globs, True)


# ---------------- regras de segredos ----------------

R = re.compile
REGRAS = [
    ("chave-privada", "Chave privada", "crítica",
     R(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP |ENCRYPTED )?PRIVATE KEY(?: BLOCK)?-----"), 0),
    ("aws-access-key", "Chave de acesso AWS", "crítica", R(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"), 0),
    ("stripe-live", "Chave Stripe de produção", "crítica", R(r"\b(?:sk|rk)_live_[0-9a-zA-Z]{20,}\b"), 0),
    ("supabase-secret", "Chave secreta do Supabase", "crítica", R(r"\bsb_secret_[A-Za-z0-9_-]{20,}"), 0),
    ("conexao-banco", "String de conexão com senha", "crítica",
     R(r"\b(?:postgres(?:ql)?|mysql|mariadb|mongodb(?:\+srv)?|rediss?|amqps?|mssql|sqlserver)://[^:\s/'\"@]+:"
       r"([^@\s'\"]{3,})@[^\s'\"]+"), 1),
    ("url-com-senha", "URL com usuário e senha", "alta", R(r"\bhttps?://[^:\s/'\"@]+:([^@\s'\"/]{3,})@[\w.-]+"), 1),
    ("github-token", "Token do GitHub", "alta", R(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{50,})\b"), 0),
    ("gitlab-token", "Token do GitLab", "alta", R(r"\bglpat-[A-Za-z0-9_-]{20,}\b"), 0),
    ("slack-token", "Token do Slack", "alta", R(r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b"), 0),
    ("webhook", "Webhook do Slack ou Discord", "alta",
     R(r"https://(?:hooks\.slack\.com/services/[A-Za-z0-9/]{20,}|(?:ptb\.|canary\.)?discord(?:app)?\.com/api/"
       r"webhooks/\d+/[\w-]{20,})"), 0),
    ("google-api-key", "Chave de API do Google", "alta", R(r"\bAIza[0-9A-Za-z_-]{35}\b"), 0),
    ("google-oauth", "Segredo OAuth do Google", "alta", R(r"\bGOCSPX-[A-Za-z0-9_-]{28}\b"), 0),
    ("openai-key", "Chave da OpenAI", "alta",
     R(r"\bsk-(?:proj|svcacct|admin)-[A-Za-z0-9_-]{40,}|\bsk-[A-Za-z0-9]{20}T3BlbkFJ[A-Za-z0-9]{20}\b"), 0),
    ("anthropic-key", "Chave da Anthropic", "alta", R(r"\bsk-ant-[a-z]+\d{2}-[A-Za-z0-9_-]{80,}"), 0),
    ("telegram-bot", "Token de bot do Telegram", "alta", R(r"\b\d{8,10}:[A-Za-z0-9_-]{35}\b"), 0),
    ("sendgrid", "Chave do SendGrid", "alta", R(r"\bSG\.[A-Za-z0-9_-]{22}\.[A-Za-z0-9_-]{43}\b"), 0),
    ("npm-token", "Token do npm", "alta", R(r"\bnpm_[A-Za-z0-9]{36}\b"), 0),
    ("pypi-token", "Token do PyPI", "alta", R(r"\bpypi-AgEIcHlwaS5vcmc[A-Za-z0-9_-]{50,}"), 0),
    ("twilio-key", "Chave do Twilio", "alta", R(r"\bSK[0-9a-f]{32}\b"), 0),
    ("mailgun", "Chave do Mailgun", "alta", R(r"\bkey-[0-9a-f]{32}\b"), 0),
    ("app-key", "APP_KEY (Laravel) preenchida", "alta", R(r"\bAPP_KEY\s*=\s*['\"]?(base64:[A-Za-z0-9+/=]{40,})"), 1),
    ("stripe-test", "Chave Stripe de teste", "baixa", R(r"\b(?:sk|rk)_test_[0-9a-zA-Z]{20,}\b"), 0),
    ("jwt", "Token JWT", "*", R(r"\beyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}"), 0),
    ("padrao-em-env", "Segredo como valor padrão de variável de ambiente", "média",
     R(r"(?:\benv|getenv|os\.getenv|os\.environ\.get)\(\s*['\"]([A-Z0-9_]*(?:KEY|SECRET|TOKEN|PASSWORD|PASSWD|PASS|PWD)"
       r"[A-Z0-9_]*)['\"]\s*,\s*['\"]([^'\"]{6,})['\"]"), 2),
]
CHAVE_SECRETA = r"(?:password|passwd|pwd|secret|token|api[_-]?key|apikey|access[_-]?key|private[_-]?key|client[_-]?secret|auth[_-]?key|senha)"
GENERICA_CODIGO = R(r"(?i)(?<![A-Za-z0-9])([A-Za-z0-9_.-]*" + CHAVE_SECRETA + r"[A-Za-z0-9_.-]*)['\"]?\s*(?:=>|:=|=|:)\s*['\"]([^'\"\s]{6,})['\"]")
GENERICA_ENV = R(r"^\s*(?:-\s*)?(?:export\s+|ENV\s+|ARG\s+|set\s+|\$env:)?([A-Za-z0-9_.-]*" + CHAVE_SECRETA +
                 r"[A-Za-z0-9_.-]*)\s*=\s*['\"]?([^\s'\"#]{4,})", re.I)
GENERICA_YAML = R(r"^\s*(?:-\s*)?([A-Za-z0-9_.-]*" + CHAVE_SECRETA + r"[A-Za-z0-9_.-]*)\s*:\s*['\"]?([^\s'\"#{}]{6,})['\"]?\s*$",
                  re.I)
PLACEHOLDER = R(r"(?i)^(?:<.*>|\$.*|\{\{.*|%.*%|\[.*\]|x{3,}.*|\*{3,}.*|\.{3,}|null|none|nil|true|false|undefined|"
                r"changeme|change_me|change-me|your[_-].*|seu[_-].*|sua[_-].*|example.*|exemplo.*|placeholder|secret|"
                r"secreto|password|senha|token|test|testing|dummy|fake|redacted|todo|tbd|hashed|required.*|nullable.*|"
                r"sometimes.*|confirmed.*|string.*|bearer|basic|_+|-+|0+|1234.*|abc.*)$")
CODIGO_NO_VALOR = R(r"[()\[\]{}]|^(?:process\.env|env\(|config\(|os\.environ|getenv|settings\.|this\.|self\.|@)|::")


def valor_generico_ok(chave: str, valor: str) -> bool:
    if PLACEHOLDER.match(valor) or CODIGO_NO_VALOR.search(valor):
        return False
    if "\\" in valor or re.match(r"(?i)^https?://[^@]*$", valor) or re.fullmatch(r"[a-z]+(?:[_.-][a-z]+)+", valor):
        return False  # nome de classe, URL sem credencial ou identificador (ex.: password_reset_tokens)
    if re.fullmatch(r"[A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)+|[A-Za-z]+", valor):
        return False  # caminho de código (obj.prop) ou palavra só de letras (nome de variável, cabeçalho)
    if re.search(r"(?i)x{3,}|\.{3}|\*{3}|<[^>]*>|example|exemplo|changeme", valor):
        return False
    if valor.lower() == chave.lower() or valor.lower().endswith(("_password", "_token", "_secret", "_key")):
        return False
    classes = sum(bool(re.search(p, valor)) for p in (r"[a-z]", r"[A-Z]", r"\d", r"[^A-Za-z0-9]"))
    return (len(valor) >= 8 and classes >= 2) or len(valor) >= 16


def papel_jwt(token: str) -> str:
    try:
        corpo = token.split(".")[1]
        dados = json.loads(base64.urlsafe_b64decode(corpo + "=" * (-len(corpo) % 4)))
        return str(dados.get("role") or dados.get("typ") or "")
    except Exception:
        return ""


ARQ_SENSIVEIS = [
    (R(r"(^|/)\.env(\.[\w.-]+)?$"), R(r"\.(example|sample|dist|template|defaults?)$"), "crítica", "Arquivo .env versionado"),
    (R(r"(^|/)id_(rsa|dsa|ecdsa|ed25519)$"), None, "crítica", "Chave SSH privada"),
    (R(r"\.(pem|key|p12|pfx|jks|keystore|ppk|kdbx)$", re.I), None, "alta", "Chave, certificado ou cofre de senhas"),
    (R(r"(^|/)(credentials|service[-_]?account[^/]*|client_secret[^/]*)\.json$", re.I), None, "alta", "Credencial em JSON"),
    (R(r"(^|/)(\.npmrc|\.pypirc|\.netrc|\.htpasswd|\.git-credentials)$"), None, "alta", "Arquivo de credenciais"),
    (R(r"(^|/)terraform\.tfstate(\.backup)?$|\.tfvars$"), None, "alta", "Estado ou variáveis do Terraform"),
    (R(r"\.(sqlite3?|db)$", re.I), None, "média", "Banco de dados versionado"),
    (R(r"\.(dump|bak|backup)$|(^|/)[^/]*(dump|backup)[^/]*\.sql$", re.I), None, "média", "Dump ou backup"),
    (R(r"\.log$", re.I), None, "média", "Log versionado"),
]
IP_RE = R(r"(?<![\w.:/-])(?:\d{1,3}\.){3}\d{1,3}(?![\w.])")
DNS_PUBLICOS = {"8.8.8.8", "8.8.4.4", "1.1.1.1", "1.0.0.1", "9.9.9.9", "208.67.222.222", "208.67.220.220"}  # varredura:ignorar
EMAIL_RE = R(r"(?<![\w.+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}\b")
EMAIL_FALSO = R(r"(?i)@(?:[\w.-]*\.)?(?:example\.(?:com|org|net)|example|test|localhost|local|invalid|"
                r"users\.noreply\.github\.com|sentry\.io|domain\.com|email\.com|exemplo\.com(?:\.br)?)$|^(?:no-?reply|"
                r"nao-?responda|user|usuario|test|teste|admin|root|you|voce|seu|fulano|john|jane|foo|bar)@|"
                r"\.(?:png|jpe?g|gif|svg|webp|js|ts|css|scss|vue|php|map)$")
CPF_RE = R(r"(?<![\d.])\d{3}\.\d{3}\.\d{3}-\d{2}(?![\d])")


def cpf_valido(txt: str) -> bool:
    d = [int(c) for c in re.sub(r"\D", "", txt)]
    if len(d) != 11 or len(set(d)) == 1 or d == [1, 2, 3, 4, 5, 6, 7, 8, 9, 0, 9]:  # 123.456.789-09: exemplo clássico
        return False
    for n in (9, 10):
        s = sum(d[i] * (n + 1 - i) for i in range(n))
        if (s * 10 % 11) % 10 != d[n]:
            return False
    return True


def analisar_linha(l: Linha) -> list[Achado]:
    if IGNORAR_LINHA.search(l.texto):
        return []
    nome = Path(l.caminho).name
    lock = nome in LOCKFILES or BUNDLES.search(l.caminho) is not None  # só regras de formato exato
    texto = l.texto if len(l.texto) <= 4000 else l.texto[:4000]
    achados: list[Achado] = []
    ocupados: list[tuple[int, int]] = []

    def add(sev, regra, desc, valor, ini, fim, nota=""):
        if any(a <= ini < b or ini <= a < fim for a, b in ocupados):
            return
        ocupados.append((ini, fim))
        achados.append(Achado(sev, regra, desc, l.caminho, l.numero, valor, l.commit, nota))

    for regra, desc, sev, rx, grupo in REGRAS:
        for m in rx.finditer(texto):
            valor = m.group(grupo)
            nota = ""
            if regra == "jwt":
                papel = papel_jwt(valor)
                if papel == "service_role":
                    sev, nota = "crítica", "JWT com role service_role (ignora RLS do Supabase)"
                elif papel == "anon":
                    sev, nota = "baixa", "JWT com role anon: público por desenho; confira se o RLS protege as tabelas"
                else:
                    sev, nota = "média", f"JWT{' (' + papel + ')' if papel else ''}: confira se é token real de sessão ou serviço"
            elif regra == "padrao-em-env" and not valor_generico_ok(m.group(1), valor):
                continue
            elif regra in ("conexao-banco", "url-com-senha") and PLACEHOLDER.match(valor):
                continue
            add(sev, regra, desc, valor, m.start(), m.end(), nota)
    if lock:
        return achados
    eh_env = nome.startswith((".env", "Dockerfile")) or nome.endswith((".env", ".ini", ".properties", ".sh", ".ps1",
                                                                      ".conf", ".cfg"))
    eh_yaml = nome.endswith((".yml", ".yaml"))
    eh_codigo = Path(nome).suffix.lower() in EXT_CODIGO
    if eh_env:
        genericas = (GENERICA_ENV,)
    elif eh_yaml:
        genericas = (GENERICA_ENV, GENERICA_YAML)
    elif eh_codigo:
        genericas = (GENERICA_CODIGO,)
    else:  # markdown, texto, json, config sem extensão conhecida
        genericas = (GENERICA_CODIGO, GENERICA_ENV)
    for rx in genericas:
        for m in rx.finditer(texto):
            chave, valor = m.group(1), m.group(2)
            if valor_generico_ok(chave, valor):
                exemplo = R(r"\.(example|sample|dist|template)$").search(nome) is not None
                add("média", "atribuicao-generica", "Possível segredo atribuído", valor, m.start(2), m.end(2),
                    f"chave {chave}" + ("; arquivo de exemplo deveria ter só placeholder" if exemplo else ""))
    for m in IP_RE.finditer(texto):
        try:
            ip = ipaddress.ip_address(m.group(0))
        except ValueError:
            continue
        antes = texto[max(0, m.start() - 12):m.start()].lower()
        if not ip.is_global or ip.is_multicast or "version" in antes or antes.endswith(("v", "/", "§")):
            continue
        if m.group(0).endswith(".0") and texto[m.end():m.end() + 1] == "/":
            continue  # definição de faixa (CIDR), típica de biblioteca
        if re.match(r"(?:1\.[23]|2\.(?:5|16|23))\.", m.group(0)) or "oid" in texto.lower():
            continue  # identificador ASN.1 (OID) de certificado, não endereço
        conhecido = m.group(0) in DNS_PUBLICOS
        add("baixa" if conhecido else "média", "ip-publico", "IP público", m.group(0), m.start(), m.end(),
            "DNS público conhecido" if conhecido else "confira se é servidor, cliente ou infraestrutura real")
    for m in EMAIL_RE.finditer(texto):
        if not EMAIL_FALSO.search(m.group(0)):
            add("baixa", "email", "E-mail (dado pessoal possível)", m.group(0), m.start(), m.end())
    for m in CPF_RE.finditer(texto):
        if cpf_valido(m.group(0)):
            add("média", "cpf", "CPF válido (dado pessoal)", m.group(0), m.start(), m.end())
    if PASTAS_TESTE.search(l.caminho):  # em teste, palpite genérico costuma ser valor fictício
        for a in achados:
            if a.regra in ("atribuicao-generica", "padrao-em-env", "cpf", "email", "ip-publico"):
                a.severidade = "baixa"
                a.nota = (a.nota + "; " if a.nota else "") + "em pasta de teste: confirme se é valor real"
    return achados


def arquivos_sensiveis(caminhos: list[str]) -> list[tuple[str, str, str]]:
    saida = []
    for c in caminhos:
        for rx, exceto, sev, desc in ARQ_SENSIVEIS:
            if rx.search(c) and not (exceto and exceto.search(c)):
                saida.append((sev, desc, c))
                break
    return saida


# ---------------- comandos ----------------

def imprimir(achados: list[Achado], cabecalho: str) -> None:
    print(f"## {cabecalho}")
    if not achados:
        print("Nenhum achado.")
        return
    for sev in SEVERIDADES:
        grupo = [a for a in achados if a.severidade == sev]
        if not grupo:
            continue
        print(f"\n### {sev.capitalize()} ({len(grupo)})")
        for a in grupo:
            onde = f"{a.caminho}:{a.numero}" if a.numero else a.caminho
            extra = []
            if a.commit == "não rastreado":
                extra.append("arquivo novo, não rastreado")
            elif a.commit:
                extra.append(f"commit {a.commit}" + (f" (+{len(a.commits) - 1} outros)" if len(a.commits) > 1 else ""))
            if a.nota:
                extra.append(a.nota)
            valor = f" — {mascarar(a.valor)}" if a.valor else ""
            print(f"- [{a.regra}] {onde} — {a.descricao}{valor}" + (f" — {'; '.join(extra)}" if extra else ""))


def cmd_segredos(a: argparse.Namespace) -> None:
    repo = checar_repo(Path(a.repo))
    globs = a.excluir or []
    achados: list[Achado] = []
    if a.modo == "arvore":
        fonte = linhas_arvore(repo, globs)
        titulo = "Segredos e dados sensíveis na árvore atual (rastreados + novos não ignorados)"
    elif a.modo == "diff":
        if not a.base:
            falhar("no modo diff, informe --base (ex.: --base main)")
        fonte = linhas_diff(repo, a.base, globs)
        titulo = f"Segredos e dados sensíveis nas linhas adicionadas desde {a.base} (inclui não commitado)"
    else:
        fonte = linhas_historico(repo, globs, a.max_commits)
        titulo = "Segredos e dados sensíveis no histórico do git (todas as branches)"
    vistos: dict[tuple, Achado] = {}
    for linha in fonte:
        for ach in analisar_linha(linha):
            if a.modo == "historico":
                chave = (ach.regra, ach.valor, ach.caminho)
                if chave in vistos:
                    vistos[chave].commits.append(ach.commit)
                    vistos[chave].commit, vistos[chave].numero = ach.commit, ach.numero  # fica o mais antigo
                    continue
                ach.commits = [ach.commit]
                vistos[chave] = ach
            achados.append(ach)
    if a.modo == "historico":
        atuais = {(x.regra, x.valor) for l in linhas_arvore(repo, globs) for x in analisar_linha(l)}
        for ach in achados:
            presente = (ach.regra, ach.valor) in atuais
            ach.nota = (ach.nota + "; " if ach.nota else "") + ("ainda na árvore atual" if presente else
                                                                 "removido da árvore, mas segue no histórico")
    # arquivos sensíveis
    if a.modo == "historico":
        adicionados = git(repo, "log", "--all", "--diff-filter=A", "--name-only", "--format=")
        caminhos = sorted({c for c in adicionados.splitlines() if c.strip()})
        atuais_arq = set(arquivos_da_arvore(repo))
        for sev, desc, c in arquivos_sensiveis(caminhos):
            if not excluido(c, globs):
                achados.append(Achado(sev, "arquivo-sensivel", desc, c, 0,
                                      nota="ainda na árvore" if c in atuais_arq else "removido, mas segue no histórico"))
    else:
        caminhos = arquivos_da_arvore(repo) if a.modo == "arvore" else sorted({l.caminho for l in linhas_diff(repo, a.base, globs)})
        rastreados = set(git(repo, "ls-files", "-z").split("\0"))
        for sev, desc, c in arquivos_sensiveis(caminhos):
            if not excluido(c, globs):
                achados.append(Achado(sev, "arquivo-sensivel", desc, c, 0,
                                      nota="rastreado pelo git" if c in rastreados else "novo, ainda não rastreado"))
    imprimir(achados, titulo)
    cont = {s: sum(1 for x in achados if x.severidade == s) for s in SEVERIDADES}
    print("\nResumo: " + ", ".join(f"{s} {n}" for s, n in cont.items()))
    print("Lembrete: achado é candidato. Leia o trecho e confirme antes de reportar; segredo real exposto pede rotação.")


QUENTES = [
    # (regra, extensões (ou nomes), regex, dica)
    ("exec-comando", {".php"}, r"\b(?:exec|shell_exec|system|passthru|proc_open|popen)\s*\(", "Execução de comando: a entrada do usuário chega aqui?"),
    ("eval-desserializacao", {".php"}, r"\beval\s*\(|\bunserialize\s*\(|\bassert\s*\(\s*\$", "eval ou unserialize com dado externo vira execução de código"),
    ("sql-montado", {".php"}, r"(?:DB::raw|whereRaw|selectRaw|orderByRaw|havingRaw|groupByRaw|DB::select|DB::statement|DB::unprepared|DB::insert|DB::update|DB::delete)\s*\((?=[^;]*\$)", "SQL com variável: confira se usa bindings"),
    ("saida-sem-escape", {".php"}, r"\{!!", "Blade sem escape: XSS se o dado vem do usuário"),
    ("mass-assignment", {".php"}, r"\$guarded\s*=\s*\[\s*\]|->forceFill\(\s*\$request|::unguard\(", "Mass assignment liberado"),
    ("csrf-excecao", {".php"}, r"validateCsrfTokens\s*\(\s*except|protected\s+\$except\s*=", "Rotas sem CSRF: só webhook com assinatura"),
    ("ssrf", {".php", ".js", ".ts", ".py"}, r"(?:Http::(?:get|post|put|send)|file_get_contents|fetch|axios\.(?:get|post)|requests\.(?:get|post)|urlopen|got)\s*\(\s*(?:\$request|\$input|req\.(?:query|body|params)|request\.(?:args|form|json|GET|POST))", "URL vinda da requisição: SSRF"),
    ("caminho-da-requisicao", {".php", ".js", ".ts", ".py"}, r"(?:Storage::\w+|file_get_contents|fopen|unlink|readfile|include|require|sendFile|readFile|createReadStream|open|send_file)\s*\(\s*(?:\$request|req\.(?:query|body|params)|request\.(?:args|form))", "Caminho vindo da requisição: path traversal"),
    ("xss-js", {".js", ".jsx", ".ts", ".tsx", ".vue", ".svelte", ".html"}, r"\.innerHTML\s*=|\.outerHTML\s*=|dangerouslySetInnerHTML|v-html=|\{@html|document\.write\(|insertAdjacentHTML", "HTML sem escape: XSS"),
    ("eval-js", {".js", ".jsx", ".ts", ".tsx", ".vue", ".mjs", ".cjs"}, r"\beval\s*\(|new\s+Function\s*\(|setTimeout\s*\(\s*['\"`]", "String executada como código"),
    ("exec-node", {".js", ".ts", ".mjs", ".cjs"}, r"child_process|\bexecSync?\s*\(|shell\s*:\s*true", "Execução de comando no Node"),
    ("sql-template", {".js", ".ts", ".mjs", ".cjs"}, r"(?i)(?:query|execute|raw|\$queryRawUnsafe)\s*\(\s*`[^`]*(?:select|insert|update|delete)[^`]*\$\{", "SQL com template string"),
    ("shell-python", {".py"}, r"subprocess\.\w+\([^)]*shell\s*=\s*True|\bos\.system\s*\(|\bos\.popen\s*\(", "Comando com shell no Python"),
    ("desserializacao-py", {".py"}, r"\bpickle\.loads?\s*\(|\byaml\.load\s*\((?![^)]*SafeLoader)|\bmarshal\.loads\s*\(|\beval\s*\(|\bexec\s*\(", "Desserialização ou execução insegura"),
    ("sql-python", {".py"}, r"\.execute\s*\(\s*f['\"]|\.execute\s*\(\s*(['\"])[^'\"]*\1\s*%\s*[\w(]|\.execute\s*\([^)]*\.format\(|\.raw\s*\(\s*f['\"]", "SQL com string formatada"),
    ("debug-ligado", {".py"}, r"^\s*DEBUG\s*=\s*True", "DEBUG ligado"),
    ("cors-aberto", {".php", ".js", ".ts", ".py", ".json", ".yml", ".yaml", ".conf"}, r"(?i)origin\s*:\s*(?:['\"]\*['\"]|true)|Access-Control-Allow-Origin['\"]?\s*[,:=]\s*['\"]\*|allowed_origins['\"]?\s*=>\s*\[\s*['\"]\*|CORS_ALLOW_ALL_ORIGINS\s*=\s*True|allow_origins\s*=\s*\[\s*['\"]\*", "CORS aberto a qualquer origem"),
    ("tls-desligado", {".php", ".js", ".ts", ".py", ".go", ".sh", ".yml", ".yaml"}, r"(?i)verify\s*=\s*False|rejectUnauthorized\s*:\s*false|NODE_TLS_REJECT_UNAUTHORIZED|CURLOPT_SSL_VERIFY(?:PEER|HOST)\s*,\s*(?:false|0)|InsecureSkipVerify\s*:\s*true|withoutVerifying\(\)|['\"]verify['\"]\s*=>\s*false|curl\s+[^\n]*(?:-k\b|--insecure)", "Verificação TLS desligada"),
    ("hash-fraco", {".php", ".js", ".ts", ".py"}, r"(?i)\b(?:md5|sha1)\s*\(|createHash\(\s*['\"](?:md5|sha1)['\"]|hashlib\.(?:md5|sha1)\(", "MD5/SHA1: nunca para senha, token ou assinatura"),
    ("aleatorio-fraco", {".php", ".js", ".ts", ".py"}, r"Math\.random\(\)|\b(?:mt_)?rand\s*\(|\brandom\.(?:random|randint|choice|choices)\(|\buniqid\s*\(", "Aleatório previsível: nunca para token, senha ou código de verificação"),
    ("segredo-no-front", {".env", ".js", ".jsx", ".ts", ".tsx", ".vue", ".svelte", ".example"}, r"\b(?:VITE|NEXT_PUBLIC|REACT_APP|NUXT_PUBLIC|EXPO_PUBLIC|PUBLIC)_[A-Z0-9_]*(?:SECRET|PRIVATE|PASSWORD|SERVICE_ROLE|SERVICE_KEY)[A-Z0-9_]*", "Variável pública do front com nome de segredo: vai para o navegador"),
    ("service-role-no-front", {".js", ".jsx", ".ts", ".tsx", ".vue", ".svelte", ".html"}, r"(?i)service_role|SUPABASE_SERVICE", "service_role em código que pode ir para o navegador"),
    ("rls-aberto", {".sql"}, r"(?i)disable\s+row\s+level\s+security|using\s*\(\s*true\s*\)|with\s+check\s*\(\s*true\s*\)|security\s+definer|grant\s+all[^;]*\bto\s+(?:anon|public)", "RLS desligado, política aberta ou SECURITY DEFINER"),
    ("baixa-e-executa", {".sh", ".ps1", ".yml", ".yaml", "Dockerfile", ".md"}, r"(?:curl|wget)[^|\n]*\|\s*(?:sudo\s+)?(?:ba|z)?sh\b|iex\s*\(?\s*(?:\(?\s*)?(?:iwr|irm|Invoke-WebRequest|Invoke-RestMethod|New-Object)", "Baixa e executa script remoto"),
    ("permissao-777", {".sh", ".ps1", ".yml", ".yaml", "Dockerfile", ".php", ".py", ".js"}, r"chmod\s+(?:-R\s+)?0?777|0o?777\b", "Permissão aberta para todos"),
    ("docker-root", {"Dockerfile", ".yml", ".yaml"}, r"^\s*USER\s+root\b|--privileged|privileged:\s*true", "Contêiner como root ou privilegiado"),
    ("docker-segredo", {"Dockerfile"}, r"^\s*(?:ENV|ARG)\s+\w*(?:PASSWORD|SECRET|TOKEN|KEY)\w*[\s=]+\S+", "Segredo gravado na imagem"),
    ("actions-risco", {".yml", ".yaml"}, r"pull_request_target|permissions:\s*write-all|\$\{\{\s*github\.event\.(?:issue|pull_request|comment|review|head_commit)[^}]*(?:title|body|head_ref|message)", "GitHub Actions: injeção ou permissão ampla"),
    ("log-sensivel", {".php", ".js", ".ts", ".py"}, r"(?i)(?:Log::\w+|logger\.\w+|logging\.\w+|console\.(?:log|info|debug|error)|error_log|print)\s*\([^)\n]*\b(?:password|senha|token|secret|authorization|cpf|card)\b", "Log com dado sensível"),
]


def cmd_pontos_quentes(a: argparse.Namespace) -> None:
    repo = checar_repo(Path(a.repo))
    globs = a.excluir or []
    regras = [(r, ext, re.compile(rx, re.M), dica) for r, ext, rx, dica in QUENTES]
    if a.modo == "diff":
        if not a.base:
            falhar("no modo diff, informe --base (ex.: --base main)")
        fonte = linhas_diff(repo, a.base, globs)
    else:
        fonte = linhas_arvore(repo, globs)
    por_regra: dict[str, list[str]] = {}
    dicas = {r: d for r, _, _, d in QUENTES}
    for l in fonte:
        if not a.incluir_testes and PASTAS_TESTE.search(l.caminho):
            continue
        if IGNORAR_LINHA.search(l.texto) or len(l.texto) > 1000 or l.caminho.endswith((".min.js", ".map")):
            continue
        if l.texto.lstrip().startswith(("//", "#", "*", "/*", "<!--", "--", "{{--")):
            continue  # comentário não executa; segredo em comentário é tratado em "segredos"
        p = Path(l.caminho)
        sufixo = ".env" if p.name.startswith(".env") and not p.suffix else p.suffix.lower()
        for regra, ext, rx, _ in regras:
            if (sufixo in ext or p.name in ext) and rx.search(l.texto):
                por_regra.setdefault(regra, []).append(f"{l.caminho}:{l.numero}  {l.texto.strip()[:140]}")
    print(f"## Pontos quentes ({'diff desde ' + a.base if a.modo == 'diff' else 'árvore atual'}"
          f"{'' if a.incluir_testes else ', sem pastas de teste'})")
    if not por_regra:
        print("Nenhum padrão de risco encontrado. Isso não substitui a leitura das entradas do sistema.")
        return
    for regra, hits in por_regra.items():
        print(f"\n### {regra} ({len(hits)}) — {dicas[regra]}")
        for h in hits[:25]:
            print(f"- {h}")
        if len(hits) > 25:
            print(f"- … +{len(hits) - 25} ocorrências")
    print("\nIsto é triagem: cada ponto só vira achado com cenário concreto de exploração.")


def sev_cvss(valor) -> str:
    try:
        n = float(valor)
    except (TypeError, ValueError):
        txt = str(valor or "").lower()
        return {"critical": "crítica", "high": "alta", "moderate": "média", "medium": "média", "low": "baixa"}.get(txt, "média")
    return "crítica" if n >= 9 else "alta" if n >= 7 else "média" if n >= 4 else "baixa"


def rodar(cmd: list[str], cwd: Path, timeout: int = 300):
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, timeout=timeout)
        return r.returncode, r.stdout.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace")
    except (OSError, subprocess.TimeoutExpired) as e:
        return -1, "", str(e)


def cmd_dependencias(a: argparse.Namespace) -> None:
    repo = checar_repo(Path(a.repo))
    rastreados = git(repo, "ls-files").splitlines()
    locks = [c for c in rastreados if Path(c).name in LOCKFILES or Path(c).name in ("requirements.txt", "go.mod")]
    print("## Dependências")
    if not locks:
        print("Nenhum arquivo de lock versionado. Sem lock, não dá para saber a versão instalada: reporte como risco.")
        return
    print("Arquivos de lock: " + ", ".join(locks))
    linhas: list[tuple[str, str]] = []
    verificado = False
    osv = shutil.which("osv-scanner")
    if osv:
        cod, out, err = rodar([osv, "scan", "source", "-r", str(repo), "--format", "json"], repo)
        if cod in (0, 1) and out.strip().startswith("{"):
            verificado = True
            dados = json.loads(out)
            for res in dados.get("results") or []:
                origem = Path(res.get("source", {}).get("path", "")).name
                for pk in res.get("packages") or []:
                    pacote = pk.get("package", {})
                    vulns = {v.get("id"): v for v in pk.get("vulnerabilities") or []}
                    for g in pk.get("groups") or []:
                        ids = g.get("ids") or []
                        v = vulns.get(ids[0], {}) if ids else {}
                        corrigido = sorted({ev["fixed"] for af in v.get("affected") or [] for rg in af.get("ranges") or []
                                            for ev in rg.get("events") or [] if "fixed" in ev})
                        apelidos = [x for x in (g.get("aliases") or []) if x.startswith("CVE-")][:1]
                        linhas.append((sev_cvss(g.get("max_severity") or v.get("database_specific", {}).get("severity")),
                                       f"{pacote.get('name')} {pacote.get('version')} ({origem}) — {', '.join(apelidos or ids[:1])} — "
                                       f"{(v.get('summary') or '').strip()[:110]}"
                                       + (f" — corrigido em {', '.join(corrigido[-2:])}" if corrigido else "")))
            print("Fonte: osv-scanner (osv.dev).")
        else:
            print(f"osv-scanner falhou (código {cod}): {(err or out).strip()[:200]}")
    if not verificado:
        if "composer.lock" in [Path(c).name for c in locks] and shutil.which("composer"):
            cod, out, err = rodar([shutil.which("composer"), "audit", "--locked", "--format=json", "--no-interaction"], repo)
            try:
                dados = json.loads(out)
                verificado = True
                adv = dados.get("advisories") or {}
                for pacote, lista in (adv.items() if isinstance(adv, dict) else []):
                    for v in lista:
                        linhas.append((sev_cvss(v.get("severity")), f"{pacote} ({v.get('affectedVersions')}) — "
                                       f"{v.get('cve') or v.get('advisoryId')} — {(v.get('title') or '')[:110]}"))
                for pacote, sub in (dados.get("abandoned") or {}).items():
                    linhas.append(("baixa", f"{pacote} — pacote abandonado" + (f"; substituto: {sub}" if sub else "")))
                print("Fonte: composer audit.")
            except json.JSONDecodeError:
                print(f"composer audit falhou: {(err or out).strip()[:200]}")
        if "package-lock.json" in [Path(c).name for c in locks] and shutil.which("npm"):
            cod, out, err = rodar([shutil.which("npm"), "audit", "--package-lock-only", "--json"], repo)
            try:
                dados = json.loads(out)
                verificado = True
                for nome, v in (dados.get("vulnerabilities") or {}).items():
                    via = [x.get("title") for x in v.get("via") or [] if isinstance(x, dict)]
                    linhas.append((sev_cvss(v.get("severity")), f"{nome} ({v.get('range')}) — {(via or ['dependência de pacote vulnerável'])[0][:110]}"
                                   + (" — correção disponível" if v.get("fixAvailable") else "")))
                print("Fonte: npm audit.")
            except json.JSONDecodeError:
                print(f"npm audit falhou: {(err or out).strip()[:200]}")
    if not verificado:
        print("NÃO VERIFICADO: nenhuma ferramenta de auditoria rodou (sem osv-scanner, composer ou npm, ou sem rede).")
        return
    if not linhas:
        print("Nenhuma vulnerabilidade conhecida nas dependências travadas.")
        return
    for sev in SEVERIDADES:
        grupo = sorted({t for s, t in linhas if s == sev})
        if grupo:
            print(f"\n### {sev.capitalize()} ({len(grupo)})")
            for t in grupo:
                print(f"- {t}")
    print("\nPergunta que decide a severidade real: o código usa a parte vulnerável do pacote? Confira antes de reportar.")


def cmd_resumo(a: argparse.Namespace) -> None:
    repo = checar_repo(Path(a.repo))
    arquivos = arquivos_da_arvore(repo)
    nomes = {Path(c).name for c in arquivos}
    stack = []
    if "composer.json" in nomes:
        stack.append("PHP" + (" / Laravel" if "artisan" in nomes else " / Symfony" if "symfony.lock" in nomes else
                              " / WordPress" if "wp-config-sample.php" in nomes or "wp-config.php" in nomes else ""))
    if "package.json" in nomes:
        deps = set()
        for c in arquivos:
            if Path(c).name == "package.json" and not PASTAS_GERADAS.search(c):
                try:
                    pj = json.loads((repo / c).read_text(encoding="utf-8"))
                    deps |= set(pj.get("dependencies", {})) | set(pj.get("devDependencies", {}))
                except (OSError, json.JSONDecodeError):
                    pass
        marcos = [n for n in ("next", "nuxt", "react", "vue", "svelte", "@angular/core", "express", "fastify", "@nestjs/core",
                              "vite", "electron", "@supabase/supabase-js", "firebase", "prisma", "laravel-vite-plugin") if n in deps]
        stack.append("Node/JS" + (f" ({', '.join(marcos)})" if marcos else ""))
    if nomes & {"requirements.txt", "pyproject.toml", "Pipfile", "setup.py", "uv.lock"}:
        stack.append("Python" + (" / Django" if "manage.py" in nomes else ""))
    for arq, nome in (("go.mod", "Go"), ("Cargo.toml", "Rust"), ("Gemfile", "Ruby"), ("pom.xml", "Java (Maven)"),
                      ("build.gradle", "Java/Kotlin (Gradle)"), ("build.gradle.kts", "Kotlin (Gradle)"),
                      ("pubspec.yaml", "Dart/Flutter"), ("firebase.json", "Firebase")):
        if arq in nomes:
            stack.append(nome)
    if any(c.endswith(".csproj") for c in arquivos):
        stack.append(".NET")
    if any(Path(c).name.startswith("Dockerfile") or Path(c).name.startswith(("docker-compose", "compose.")) for c in arquivos):
        stack.append("Docker")
    if any(c.startswith(".github/workflows/") for c in arquivos):
        stack.append("GitHub Actions")
    if any(c.startswith("supabase/") for c in arquivos):
        stack.append("Supabase (pasta supabase/)")
    if any(c.endswith(".tf") for c in arquivos):
        stack.append("Terraform")
    branch = git(repo, "branch", "--show-current").strip() or "(HEAD destacado)"
    pendentes = [l for l in git(repo, "status", "--porcelain").splitlines() if l.strip()]
    remotos = git(repo, "remote", "-v").split()
    hosts = sorted({re.sub(r"^(?:https?://|git@)([^/:]+).*", r"\1", r) for r in remotos[1::3]}) if remotos else []
    commits = git(repo, "rev-list", "--all", "--count", ok=(0, 128)).strip() or "0"
    print("## Resumo do repositório")
    print(f"- Pasta: {repo}")
    print(f"- Stack detectada: {', '.join(stack) or 'não identificada pelos arquivos'}")
    print(f"- Branch: {branch}; commits (todas as branches): {commits}; alterações não commitadas: {len(pendentes)}")
    print(f"- Remoto: {', '.join(hosts) if hosts else 'nenhum (repositório só local)'}")
    print(f"- Arquivos na árvore (rastreados + novos não ignorados): {len(arquivos)}")
    faltam = []
    for nome in (".env", ".env.local", "id_rsa", "chave.pem", "chave.key", "credentials.json"):
        r = subprocess.run(["git", "-C", str(repo), "check-ignore", "-q", "--no-index", nome], capture_output=True)
        if r.returncode == 1:
            faltam.append(nome)
    print("- .gitignore: " + ("cobre .env, chaves e credenciais" if not faltam else
                              f"NÃO cobre: {', '.join(faltam)} (risco de commit acidental)"))
    env_hist = [l for l in git(repo, "log", "--all", "--diff-filter=A", "--name-only", "--format=").splitlines()
                if re.search(r"(^|/)\.env(\.[\w.-]+)?$", l) and not re.search(r"\.(example|sample|dist|template)$", l)]
    print("- .env já commitado alguma vez: " + (", ".join(sorted(set(env_hist))) if env_hist else "não"))
    ferramentas = {n: bool(shutil.which(n)) for n in ("osv-scanner", "composer", "npm", "gitleaks", "semgrep", "trivy")}
    print("- Ferramentas: " + ", ".join(f"{n} {'sim' if ok else 'não'}" for n, ok in ferramentas.items()))


def main() -> None:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except AttributeError:
            pass
    ap = argparse.ArgumentParser(description="Varredura de segurança (só leitura).")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def comum(p, modos):
        p.add_argument("--repo", default=".")
        if modos:
            p.add_argument("--modo", choices=modos, default="arvore")
            p.add_argument("--base", help="ref base para o modo diff, ex.: main")
            p.add_argument("--excluir", action="append", metavar="GLOB")

    p = sub.add_parser("resumo", help="stack, git, .gitignore e ferramentas")
    comum(p, None)
    p.set_defaults(f=cmd_resumo)
    p = sub.add_parser("segredos", help="chaves, senhas, arquivos sensíveis, IPs, e-mails, CPFs")
    comum(p, ["arvore", "diff", "historico"])
    p.add_argument("--max-commits", type=int)
    p.set_defaults(f=cmd_segredos)
    p = sub.add_parser("pontos-quentes", help="trechos de código de risco para leitura")
    comum(p, ["arvore", "diff"])
    p.add_argument("--incluir-testes", action="store_true")
    p.set_defaults(f=cmd_pontos_quentes)
    p = sub.add_parser("dependencias", help="vulnerabilidades conhecidas nas dependências")
    comum(p, None)
    p.set_defaults(f=cmd_dependencias)
    args = ap.parse_args()
    args.f(args)


if __name__ == "__main__":
    main()
