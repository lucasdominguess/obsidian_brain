# Obsidian Brain — time de agentes e skills

Vault do Obsidian versionado no git. É a fonte única do time de desenvolvimento: as instruções de cada agente, as
skills com os seus anexos e as decisões (ADRs). O conteúdo é neutro, sem nome de ferramenta; um publicador traduz e
grava no formato de cada ferramenta (destino). Hoje o destino é o OpenBot; o Claude Code entra na fase 2 do plano
`Plans/2026-12-17-arquitetura-multidestino.md`. As decisões estão nos ADRs 0002, 0003 e 0004.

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
├── Destinos/<ferramenta>/      configuração de cada destino neste computador (*.local.json, fora do git)
├── tools/
│   ├── publicar.py             publica em todos os destinos
│   ├── publicador/             vault.py (lê e valida) + um arquivo por destino (openbot.py)
│   └── medir-tokens-openbot.py
├── ADRs/                       decisões duráveis
└── Plans/                      planos sobre o próprio vault (planos de projeto ficam no plans/ de cada projeto)
```

---

## Agentes

Cada agente é uma pasta em `Agentes/` com um `agente.md`. O frontmatter é a ficha (o Obsidian mostra como
Propriedades) e o corpo são as instruções.

| Campo | O que é |
| --- | --- |
| `nome` | nome exibido (ex.: `Sagitário A`); o nome da pasta é o identificador (slug) |
| `descricao` | descrição curta do agente; no OpenBot é colada à mão no perfil (meta: até 400 caracteres) |
| `skills` | skills que o agente recebe (nomes das pastas em `Skills/`) |
| `regras_do_time` | `true` anexa o `Agentes/_comum.md` às instruções; `false` para quem não programa (Phoenix A, Betelgeuse, Lunna) |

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

## Skills

Cada skill é uma pasta `Skills/<grupo>/<skill>/` com um `SKILL.md` e os anexos dela. Grupos: `dev`, `ops`, `fin`,
`design`.

- Frontmatter: `name` (igual ao nome da pasta) e `description` (obrigatória para publicar; até 1.024 caracteres; diga o
  que a skill faz e quando usar). `tags` é só do Obsidian e não é publicada.
- Anexos ficam em subpastas da skill e são citados pelo caminho relativo: `referencias/dto-pattern.md`,
  `ferramentas/varredura.py`, `packs/geral.md`. O publicador confere se cada um existe.
- A skill define o padrão; os valores concretos de cada projeto (test runner, branches, deploy) vêm do "Perfil do
  projeto" no `AGENTS.md` dele. Em conflito, o projeto vence.
- Caminhos sempre relativos, nunca absolutos.

---

## Editar e publicar

1. Edite no vault (`Agentes/...` ou `Skills/...`). Nunca edite à mão o que foi publicado num destino.
2. Publique entre tarefas (no OpenBot, mudar o `AGENTS.md` no meio de uma conversa reenvia o arquivo inteiro):
   ```powershell
   python tools/publicar.py                 # valida e publica em todos os destinos
   python tools/publicar.py --validar       # só valida o vault
   python tools/publicar.py --check         # só confere se algo foi editado fora do vault
   python tools/publicar.py --agente vega --dry-run
   ```
3. Se mudou a `descricao` de um agente, cole o texto na Descrição dele no OpenBot.
4. Commit no vault.

Primeira vez num computador: copie `Destinos/openbot/workspaces.example.json` para
`Destinos/openbot/workspaces.local.json` e preencha a pasta do workspace de cada agente.

### Destino OpenBot

O publicador grava, no workspace de cada agente, o `AGENTS.md` (instruções + `*.local.md` + `_comum.md`; é o item
"Instruções" do perfil) e as skills do agente em `.claude/skills/` e `.agents/skills/`. Skills do próprio OpenBot
(pasta com `.openbot-managed.json`) nunca são tocadas; as publicadas pelo vault levam o marcador
`.publicado-pelo-vault.json`. O `--check` também acusa skill sem marcador nenhum (criada pelo skill learning, que fica
desligado).

### Medir custo

```powershell
python tools/medir-tokens-openbot.py --desde AAAA-MM-DDTHH:MM --ferramentas
```

O script lê as transcrições dos agentes e conta cada resposta uma vez só.

---

## O time

**Phoenix A** orquestra e não lê código. **Sirius** planeja (só nos gatilhos G1 banco, G2 criação complexa e G3
refatoração), **Sagitário A** faz backend, **Bellatrix** front-end, **Alfa Centauri** testes e checagem de dados
sensíveis em `.md`, **Vega** documentação OpenAPI e **Rigel** revisão. Os fluxos N0, N1 e N2 estão em
`Agentes/phoenix-a/agente.md`.

**Como o time trabalha (ADR 0003).** Cada projeto é uma pasta isolada numa raiz de projetos; a raiz fica em
`Agentes/phoenix-a/projetos.local.md`, fora do git. Planos e relatórios ficam em `plans/` do projeto, ignorado pelo
git. As instruções não citam projeto nem stack: stack e comandos vêm do "Perfil do projeto". Uma tarefa por conversa.
Ressalvas não bloqueantes são corrigidas numa rodada só, no fim. Aprendizado: relatórios fecham com `Lição:` quando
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
