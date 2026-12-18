# Obsidian Brain — time de agentes e skills

Vault do Obsidian versionado no git. É a fonte única do time de desenvolvimento: as instruções de cada agente, as
skills com os seus anexos e as decisões (ADRs). O conteúdo é neutro, sem nome de ferramenta; um publicador traduz e
grava no formato de cada ferramenta (destino). Destinos: OpenBot e Claude Code. Plano em
`Plans/2026-12-17-arquitetura-multidestino.md`; decisões nos ADRs 0002, 0003 e 0004.

```
Obsidian-LD/
├── Agentes/                    o time, sem nome de ferramenta
│   ├── _comum.md               regras do time (entram nos agentes com regras_do_time: true)
│   └── <slug>/
│       ├── agente.md           ficha no frontmatter + instruções
│       ├── *.example.md        modelo de dado pessoal
│       └── *.local.md          dado pessoal preenchido (fora do git)
├── Skills/<grupo>/<skill>/     uma pasta por skill, no formato Agent Skills
│   ├── SKILL.md
│   └── referencias/ modelos/ ferramentas/ packs/   anexos da skill
├── Destinos/
│   ├── openbot/                workspaces.local.json: pasta de cada agente (fora do git; modelo no .example)
│   └── claude/                 config.json: modelo e esforço; pastas.local.json: caminhos (fora do git)
├── tools/
│   ├── publicar.py             publica em todos os destinos
│   ├── publicador/             vault.py (lê e valida), openbot.py, claude.py, trava.py (hook do Claude Code)
│   └── paridade/               projeto e tarefas de referência para comparar os destinos
├── .githooks/                  pre-commit valida; post-commit e post-merge publicam
├── ADRs/                       decisões duráveis sobre o time (ADR de projeto fica no projeto, em docs/adr/)
└── Plans/                      planos sobre o próprio vault (planos de projeto ficam no plans/ de cada projeto)
```

---

## Agentes

Cada agente é uma pasta em `Agentes/` com um `agente.md`. O frontmatter é a ficha (o Obsidian mostra como
Propriedades) e o corpo são as instruções.

| Campo | O que é |
| --- | --- |
| `nome` | nome exibido (ex.: `Sagitário A`); o nome da pasta é o identificador (slug) |
| `descricao` | o que o agente faz e quando chamá-lo, sem nome de ferramenta. O OpenBot acrescenta a frase sobre o `AGENTS.md` (veja com `--descricoes`); meta: até 400 caracteres no total |
| `skills` | skills que o agente recebe (nomes das pastas em `Skills/`) |
| `pre_carregar` | skills que entram no contexto ao abrir o agente: só a que é a função dele e não depende de stack |
| `regras_do_time` | `true` anexa o `Agentes/_comum.md` às instruções; `false` para quem não programa (Phoenix A, Betelgeuse, Lunna) |
| `edita_projeto` | `false`: só grava em `plans/` do projeto e na pasta pessoal (Phoenix A, Rigel, UY Scuti, Alnitak, Betelgeuse, Lunna) |
| `delega` | `true` só no Phoenix A: chama os outros agentes e, no Claude Code, é a sessão principal |
| `git` | `nenhum`, `leitura` (status, diff, log...) ou `commit` (sem push, merge, rebase, reset --hard, --force) |
| `reporta_a` | a quem devolve quando trava ou fica sem instruções: `phoenix-a` ou `usuario` |

Dados pessoais (perfil do investidor, do ouvinte, de estilo, raiz de projetos) ficam em `*.local.md`, fora do git, e
são anexados às instruções na publicação. O modelo de cada um está no `*.example.md` ao lado.

### Trecho que vale só para uma ferramenta

Instrução que só faz sentido num destino fica entre marcadores, cada um sozinho na linha:

```markdown
<!-- so:openbot -->
- Memória nativa do OpenBot: ...
<!-- /so -->
```

Os marcadores somem da saída e o trecho vai só para os destinos listados (`so:openbot,claude` para mais de um). No modo
leitura do Obsidian os marcadores não aparecem.

### Caminho que depende do destino

Cada ferramenta instala skills e pastas de trabalho num lugar. No texto, use a marca; o publicador troca pelo caminho
absoluto de cada destino:

| Marca | Onde vale | Vira |
| --- | --- | --- |
| `{{SKILL_DIR}}` | dentro de uma skill | a pasta dessa skill |
| `{{SKILL_DIR:<skill>}}` | skill (de outra que vai junto) ou agente (de skill dele) | a pasta da skill citada |
| `{{AGENT_HOME}}` | só nas instruções de agente | a pasta pessoal do agente (no OpenBot, o workspace) |

Skill fala em "sua pasta pessoal" e o agente diz onde ela fica. O `--validar` recusa marca desconhecida ou fora do lugar.

## Skills

Cada skill é uma pasta `Skills/<grupo>/<skill>/` com um `SKILL.md` e os anexos dela. Grupos: `dev`, `ops`, `fin`,
`design`.

- Frontmatter: `name` (igual ao nome da pasta) e `description` (obrigatória para publicar; até 1.024 caracteres; diga o
  que a skill faz e quando usar). `tags` é só do Obsidian e não é publicada. Campos extras do Claude Code, como `paths`
  (só se oferece sozinha com arquivo que casa com o padrão) e `disable-model-invocation: true` (só abre quando o
  usuário chama), vão só para esse destino.
- Skill de uma stack diz isso na `description` e em `paths`. O que vale para qualquer stack fica em skill própria
  (ex.: skill-principios-backend ao lado das de Laravel).
- Anexos ficam em subpastas da skill e são citados pelo caminho relativo: `referencias/dto-pattern.md`,
  `ferramentas/varredura.py`, `packs/geral.md`. O publicador confere se cada um existe.
- A skill define o padrão; os valores concretos de cada projeto (test runner, branches, deploy) vêm do "Perfil do
  projeto" no `AGENTS.md` dele. Em conflito, o projeto vence.
- Caminhos relativos à pasta da skill ou com as marcas acima; nunca absolutos.

---

## Editar e publicar

1. Edite no vault (`Agentes/...` ou `Skills/...`). Nunca edite à mão o que foi publicado num destino.
2. Publique entre tarefas (no OpenBot, mudar o `AGENTS.md` no meio de uma conversa reenvia o arquivo inteiro). Com os
   hooks ligados, o commit já publica (veja abaixo). À mão:
   ```powershell
   python tools/publicar.py                 # valida e publica em todos os destinos
   python tools/publicar.py --validar       # só valida o vault
   python tools/publicar.py --check         # só confere se algo foi editado fora do vault
   python tools/publicar.py --agente vega --dry-run
   python tools/publicar.py --destino claude      # só um destino (openbot | claude)
   python tools/publicar.py --saida C:\caminho\teste   # grava numa pasta de teste
   python tools/publicar.py --forcar        # grava mesmo com turno rodando no OpenBot
   ```
   Com turno rodando no OpenBot (lido em `%APPDATA%\OpenBot\openbot.db`, só leitura), o publicador não grava nele:
   mostra `ADIADO`, publica nos outros destinos e sai com código 3. Turno marcado como rodando há mais de 12 horas é
   tratado como sobra e só gera aviso.
3. Se mudou a `descricao` de um agente, rode `python tools/publicar.py --descricoes --destino openbot` e cole o texto
   na Descrição dele no OpenBot.
4. Commit no vault.

**Hooks do git** (`.githooks/`, versionados). Ligue uma vez por clone: `git config core.hooksPath .githooks`.

- `pre-commit`: se o commit mexe em `Agentes/`, `Skills/`, `Destinos/` ou no publicador, roda `--validar` e barra o
  commit com erro. Pular uma vez: `git commit --no-verify`.
- `post-commit` e `post-merge`: se o que entrou mexe nessas pastas, publica nos destinos (OpenBot só sem turno
  rodando). Não publica se houver mudança não commitada nelas, para rascunho não chegar aos agentes. Para não
  publicar num commit: `VAULT_SEM_PUBLICAR=1 git commit ...`.

**Primeira vez num computador** (Python 3.10+ e o vault clonado na branch de trabalho):

1. `git config core.hooksPath .githooks`
2. Claude Code: copie `Destinos/claude/pastas.example.json` para `pastas.local.json` e preencha a pasta do Claude Code
   (`~/.claude`) e a raiz das pastas pessoais dos agentes.
3. OpenBot, só se ele estiver instalado nesse computador: copie `Destinos/openbot/workspaces.example.json` para
   `workspaces.local.json` com a pasta do workspace de cada agente. Sem esse arquivo, o destino é pulado.
4. Dados pessoais (`Agentes/**/*.local.md`) não vão pelo git: copie à mão do outro computador, se quiser os mesmos
   perfis; sem eles, os agentes funcionam e o publicador só avisa.
5. `python tools/publicar.py`. Daí em diante, cada `git pull` com mudança no time publica sozinho (post-merge).

### Destino OpenBot

O publicador grava, no workspace de cada agente, o `AGENTS.md` (instruções + `*.local.md` + `_comum.md`; é o item
"Instruções" do perfil) e as skills do agente em `.claude/skills/` e `.agents/skills/`. Skills do próprio OpenBot
(pasta com `.openbot-managed.json`) nunca são tocadas; as publicadas pelo vault levam o marcador
`.publicado-pelo-vault.json`. O `--check` também acusa skill sem marcador nenhum (criada pelo skill learning, que fica
desligado).

### Destino Claude Code

O publicador grava em `~/.claude` (o caminho vem do `pastas.local.json`):

- `skills/<skill>/`: todas as skills com `description`, globais (valem em qualquer projeto). Nunca toca `skills/synced`,
  que vem da conta.
- `agents/<slug>.md`: um subagente por agente, com modelo e esforço do `Destinos/claude/config.json` (Phoenix A no
  modelo principal; os outros no de execução), as skills de `pre_carregar` e a trava.
- `hooks/vault/trava.py`: hook `PreToolUse` que aplica `git` e `edita_projeto` da ficha. Cada agente só é checado nas
  próprias chamadas. A leitura de comando de terminal é heurística: pega o descuido, não quem quer contornar.
- A pasta pessoal de cada agente fica em `<agentes>/<slug>` (só é criada, nunca apagada).

Só atualiza ou remove o que ele mesmo gravou (skill com `.publicado-pelo-vault.json`, agente com o cabeçalho "Gerado a
partir do vault"). Para diagnosticar a trava, defina `TRAVA_LOG=<arquivo>` antes de abrir o Claude Code: cada chamada
checada é registrada nele.

**Modo time num projeto:** `.claude/settings.local.json` com `{ "agent": "phoenix-a" }` faz da sessão o Phoenix A, que
delega ao time. Sem ele, a sessão é o Claude Code comum e o time aparece como subagentes. O modelo de projeto
(`modelos/AGENTS.md.template` da skill-planner) explica; o Sirius cria o arquivo em projeto novo só se o usuário pedir.

### Paridade entre destinos

 `tools/paridade/tarefas.md` tem três tarefas de referência (bug, função nova e revisão)
sobre um projeto montado por `tools/paridade/montar.py`; `tools/paridade/conferir.py` confere os critérios objetivos.
Resultados em `Plans/paridade/`.

---

## O time

**Phoenix A** orquestra e não lê código. **Sirius** planeja (só nos gatilhos G1 banco, G2 criação complexa e G3
refatoração), **Sagitário A** faz backend, **Bellatrix** front-end, **Alfa Centauri** testes e checagem de dados
sensíveis em `.md`, **Vega** documentação OpenAPI e **Rigel** revisão. Os fluxos N0, N1 e N2 estão em
`Agentes/phoenix-a/agente.md`.

**Como o time trabalha (ADR 0003).** Cada projeto é uma pasta isolada numa raiz de projetos; a raiz fica em
`Agentes/phoenix-a/projetos.local.md`, fora do git. Planos e relatórios ficam em `plans/` do projeto, ignorado pelo
git. As instruções não citam projeto nem stack: stack e comandos vêm do "Perfil do projeto". Uma tarefa por conversa.
Ressalvas não bloqueantes são corrigidas numa rodada só, no fim. Ninguém do time commita (decisão de 2026-12-18):
os agentes deixam as mudanças na branch de trabalho, sugerem a mensagem de commit e o usuário commita à mão; a ficha
deles tem `git: leitura`, e a trava barra `git add` e `commit` no Claude Code. Aprendizado: relatórios fecham com `Lição:` quando
houve volta ou erro; o usuário faz a triagem, e a lição aprovada vira regra no vault.

**Antares** é o designer: layouts de tela, banners, posts e artes. Usa a skill `skill-design-visual` (com o script
`ferramentas/design.py`) e a `skill-front`. Em projeto, só mexe nos arquivos de visual da tarefa; tela nova sai dele
como mockup e spec para a Bellatrix. O gosto do usuário e as marcas ficam em `Agentes/antares/perfil-estilo.local.md`.

**UY Scuti** é o especialista em segurança, para qualquer projeto. Só lê: nunca edita o repositório, nunca testa uma
credencial encontrada e mascara todo valor. Usa a skill `skill-varredura-seguranca` com o script
`ferramentas/varredura.py`. Entra no fluxo de dev quando a tarefa cai num gatilho de segurança, depois do QA e antes do
Rigel; em plano N2, uma vez por fase. A pedido, varre o projeto inteiro ou, antes de publicar, o histórico do git.

**Alnitak** é o auditor de prontidão para produção (Go/No-Go), para qualquer projeto e linguagem. Só lê o código;
escreve o relatório em `plans/auditoria/` do projeto, monta o plano de remediação que o Phoenix A executa lote a lote e,
ao fim de cada lote, verifica o que foi corrigido. Usa a skill `skill-auditoria-producao` (com `packs/` e `modelos/`) e
a skill-varredura-seguranca pelo script. Melhoria nos packs chega ao vault como proposta, e quem aplica é o usuário.

**Betelgeuse** pesquisa ações, FIIs e ETFs da B3 (skill `skill-pesquisa-b3`) e **Lunna** faz a versão para ler ou
ouvir de qualquer texto longo (skill `skill-texto-falado`). Os dois ficam fora do fluxo de dev
(`regras_do_time: false`); os perfis do investidor e do ouvinte ficam nos `*.local.md` deles.

---

## Antes de commitar

Este repositório vai para o GitHub. Em qualquer arquivo versionado (README, skill, ADR, plano, modelo):

- Nada de chave, token, senha, certificado, conteúdo de `.env`, IP ou host real, e-mail ou caminho com nome de usuário
  (`C:\Users\<nome>`, `/home/<nome>`). Use placeholder: `<SUA_CHAVE>`, `C:\caminho\...`.
- Ficam fora do git: `Agentes/**/*.local.md`, `Destinos/**/*.local.json`, `.claude/settings.local.json` e o
  `data.json` do Local REST API.
- README e outros `.md` alterados por uma tarefa passam pela checagem de dados sensíveis do Alfa Centauri antes do
  resumo final; vale para o vault e para qualquer projeto.
