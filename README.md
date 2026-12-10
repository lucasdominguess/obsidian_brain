# Obsidian Brain — base de conhecimento dos agentes de IA

Vault do Obsidian versionado no git. Guarda as skills, os exemplos de código, as decisões técnicas (ADRs) e a fonte
das instruções dos agentes. Tem dois consumidores:

| Quem | Como usa o vault | Precisa de |
| --- | --- | --- |
| **Claude Code** (CLI, app desktop, IDE) | MCP `obsidian-brain-mcp` (`mcp-server/`) lê `Skills/`, `Docks/`, `ADRs/` e `Plans/`. Os agentes globais `audit-code` e `refactor-code` vêm de `agente/*.md`. | Variável `OBSIDIAN_BRAIN_ROOT` apontando para o clone |
| **Time de agentes do OpenBot** | Recebe instruções e skills publicadas por `tools/publicar-openbot.py`. Consulta `ADRs/` pelo MCP `obsidian` nativo, só leitura. | `tools/openbot-agentes.local.json` (por computador) |

As decisões estão em `ADRs/0002-time-openbot-fonte-unica-no-vault.md` e `ADRs/0003-time-openbot-projetos-isolados-e-licoes.md`.

---

## Estrutura

- `Skills/dev/` — skills de engenharia: layers, back, front, qa, unit-tests, dto-filler, secur, infra, swagger-docs, supabase,
  postman-crud, varredura-seguranca (UY Scuti) e auditoria-producao (Alnitak).
- `Skills/ops/` — processo: planner, memory, core, mentor, notebooklm, texto-falado (Lunna) e o guia `mcp-setup`.
- `Skills/fin/` — mercado financeiro: pesquisa de ativos da B3 (Betelgeuse).
- `Skills/design/` — design visual de telas, banners e artes (Antares).
- `Docks/code-snippets/` — exemplos de código citados pela skill-layers (vão junto dela na publicação para o OpenBot).
- `Docks/design-tools/design.py` — script da skill-design-visual: render de HTML/SVG em PNG, folha de direções,
  revisão visual, contraste, paleta e exportação (vai junto da skill, na pasta `ferramentas/`).
- `Docks/security-tools/varredura.py` — script da skill-varredura-seguranca, só leitura: segredos e dados pessoais (árvore,
  diff ou histórico do git, com valores mascarados), pontos quentes de código e dependências vulneráveis (osv-scanner ou
  composer/npm audit). Vai junto da skill, na pasta `ferramentas/`; roda em qualquer projeto com
  `python Docks/security-tools/varredura.py segredos --repo <projeto>`.
- `Docks/auditoria/` — base fixa da skill-auditoria-producao: `packs/` (checklists e comandos permitidos por stack: geral,
  php-laravel, python, node) e `modelos/` (relatório e plano de remediação). Vão junto da skill, nas pastas `packs/` e
  `modelos/`.
- `Docks/templates/AGENTS.md.template` — modelo de `AGENTS.md` e `CLAUDE.md` para projetos novos (vai junto da
  skill-planner do Sirius, na pasta `modelos/`).
- `ADRs/` — decisões arquiteturais duráveis (ver skill-memory).
- `Plans/` — planos sobre o próprio vault. Planos de projeto ficam no `plans/` de cada repositório.
- `agente/audit-code.md`, `agente/refactor-code.md` — fonte dos agentes globais do Claude Code (cópia em `~/.claude/agents/`).
- `agente/openbot/` — fonte do time do OpenBot: `_comum.md`, `<agente>/instrucoes.md`, `<agente>/descricao.md` e `matriz-skills.json`.
- `mcp-server/` — servidor MCP em Node.js.
- `mcp-config/` — templates de configuração do MCP por agente ou IDE.
- `plugin/obsidian-brain/` — source do plugin que registra o MCP no app do Claude.
- `tools/` — `brain-init.mjs` (injeta o MCP nas configs), `publicar-openbot.py` e `medir-tokens-openbot.py`.
- `brain-bootstrap.md`, `setup-environment.md` — roteiro para configurar o MCP numa máquina nova.

---

## Time do OpenBot

**Phoenix A** orquestra e não lê código. **Sirius** planeja (só nos gatilhos G1 banco, G2 criação complexa e G3
refatoração), **Sagitário A** faz backend, **Bellatrix** front-end, **Alfa Centauri** testes e checagem de dados
sensíveis em `.md`, **Vega** documentação OpenAPI e **Rigel** revisão. Os fluxos N0, N1 e N2 estão em
`agente/openbot/phoenix-a/instrucoes.md`.

**Como o time trabalha (ADR 0003).** Cada projeto é uma pasta isolada numa raiz de projetos; a raiz fica em
`agente/openbot/phoenix-a/projetos.local.md`, fora do git (modelo no `.example.md` ao lado). Planos e relatórios ficam
em `plans/` do projeto, ignorado pelo git. As instruções não citam projeto, stack nem modelo: stack e comandos vêm do
"Perfil do projeto", e o modelo de cada agente é escolhido na interface do OpenBot. Uma tarefa por conversa. Ressalvas
não bloqueantes são corrigidas numa rodada só, no fim. O Phoenix A não recebe o `_comum.md` (`"comum": null`).
Aprendizado: relatórios fecham com `Lição:` quando houve volta ou erro; o usuário faz a triagem, e a lição aprovada
vira regra no vault, publicada com `tools/publicar-openbot.py`. O `--check` também acusa skill sem marcador (criada
pelo skill learning, que fica desligado).

**Betelgeuse** pesquisa ações, FIIs e ETFs da B3, fora do fluxo de dev: não recebe o `_comum.md` (`"comum": null` na
matriz) e usa a skill `Skills/fin/skill-pesquisa-b3.md`. O perfil do investidor fica em
`agente/openbot/betelgeuse/perfil-investidor.local.md`, fora do git; o modelo está no `.example.md` ao lado.

**Lunna** faz a versão para ler ou ouvir de qualquer relatório ou texto longo, com a skill
`Skills/ops/skill-texto-falado.md`. Também fica fora do fluxo de dev (`"comum": null`). O perfil do ouvinte (tratamento,
tom, termos) fica em `agente/openbot/lunna/perfil-ouvinte.local.md`, fora do git. O áudio em MP3 é gerado pelo projeto
`tts` (edge-tts), fora deste vault.

**Antares** é o designer: layouts de tela, banners, posts e artes. Usa a skill `Skills/design/skill-design-visual.md`
(com o script `Docks/design-tools/design.py`) e a `skill-front`, e recebe o `_comum.md` porque também trabalha em
repositório. Em projeto, só mexe nos arquivos de visual da tarefa; tela nova sai dele como mockup e spec para a
Bellatrix. O gosto do usuário e as marcas ficam em `agente/openbot/antares/perfil-estilo.local.md`, fora do git.

**UY Scuti** é o especialista em segurança, para qualquer projeto. Só lê: nunca edita o repositório, nunca testa uma
credencial encontrada e mascara todo valor. Usa a skill `Skills/dev/skill-varredura-seguranca.md` com o script
`Docks/security-tools/varredura.py`. Entra no fluxo de dev quando a tarefa cai num gatilho de segurança (login e
permissões, upload, webhook, dado pessoal ou financeiro, `.env`/config/deploy, SQL ou shell montados à mão, dependência
nova), depois do QA e antes do Rigel; em plano N2, uma vez por fase. Salva o relatório em `plans/seguranca/` do projeto
quando `plans/` é ignorado pelo git (senão, no próprio workspace). A pedido do usuário, varre o projeto inteiro ou, antes de publicar, o histórico do git. O
Rigel mantém o checklist leve de segurança e não repete o que o UY Scuti já apontou.

**Alnitak** é o auditor de prontidão para produção (Go/No-Go), para qualquer projeto e linguagem: segurança, banco,
regras de negócio, deploy, dependências e qualidade. Só lê o código; escreve o relatório em `plans/auditoria/` do
projeto quando `plans/` é ignorado pelo git (senão, no próprio workspace), monta o plano de remediação que o Phoenix A
executa lote a lote e, ao fim de cada lote, verifica o que foi corrigido. Usa a skill
`Skills/dev/skill-auditoria-producao.md` (com `Docks/auditoria/`) e a skill-varredura-seguranca pelo script. O que ele
aprende entre auditorias (registro e aprendizados) fica no workspace dele, fora do git; melhoria nos packs chega ao vault
como proposta, e quem aplica é o usuário.

### Editar e publicar

1. Edite no vault: `agente/openbot/...` ou `Skills/...`. Nunca edite o `AGENTS.md` do workspace do agente à mão.
2. Entre tarefas, publique:
   ```powershell
   python tools/publicar-openbot.py            # todos os agentes
   python tools/publicar-openbot.py --check    # só confere se algo foi editado fora do vault
   python tools/publicar-openbot.py --agente vega --dry-run
   ```
3. Se mudou um `descricao.md`, cole o texto na Descrição do agente no OpenBot (até 400 caracteres).
4. Commit no vault.

Primeira vez num computador: copie `tools/openbot-agentes.local.example.json` para `tools/openbot-agentes.local.json`
e preencha o caminho do workspace de cada agente.

### Medir custo

```powershell
python tools/medir-tokens-openbot.py --desde AAAA-MM-DDTHH:MM --ferramentas
```

O script lê as transcrições dos agentes e conta cada resposta uma vez só.

---

## MCP do Claude Code numa máquina nova

### 1. Clonar e definir `OBSIDIAN_BRAIN_ROOT`

```powershell
git clone <URL_DO_REPO> C:\caminho\Obsidian-LD
[System.Environment]::SetEnvironmentVariable("OBSIDIAN_BRAIN_ROOT", "C:\caminho\Obsidian-LD", "User")
```

Feche e reabra o terminal e a IDE. No Linux ou macOS, `export OBSIDIAN_BRAIN_ROOT="<caminho>"` no `~/.bashrc` ou `~/.zshrc`.

### 2. Instalar as dependências do MCP

```powershell
cd <BRAIN_ROOT>/mcp-server
npm install
```

Atrás de proxy corporativo com certificado próprio, aponte o certificado (`npm config set cafile <arquivo.pem>`) em vez
de desligar a verificação TLS.

### 3. Registrar o MCP

Mescle em `mcpServers` do arquivo de configuração do agente:

```json
{
  "mcpServers": {
    "obsidian-brain-mcp": {
      "command": "node",
      "args": ["<BRAIN_ROOT>/mcp-server/index.js"],
      "env": { "OBSIDIAN_BRAIN_ROOT": "<BRAIN_ROOT>" }
    }
  }
}
```

| Agente | Arquivo | Chave |
| --- | --- | --- |
| Claude Code CLI | `%USERPROFILE%\.claude\settings.json` | `mcpServers` |
| Claude Desktop | `%APPDATA%\Claude\claude_desktop_config.json` | `mcpServers` |
| Cursor | `%USERPROFILE%\.cursor\mcp.json` | `mcpServers` |
| VS Code (Copilot) | `%APPDATA%\Code\User\mcp.json` | `servers` (com `"type": "stdio"`) |
| Cline/Roo | `...\globalStorage\rooveterinaryinc.roo-cline\settings\cline_mcp_settings.json` | `mcpServers` |
| Antigravity | `%USERPROFILE%\.gemini\antigravity\mcp_config.json` | `mcpServers` + `$typeName` |

Detalhes em `Skills/ops/mcp-setup.md`; blocos prontos em `mcp-config/agents/`. Ou deixe o script fazer, com backup:

```powershell
node tools/brain-init.mjs --brain-root "<BRAIN_ROOT>" --agent claude-code   # --print para só mostrar
```

### 4. Validar

Numa conversa nova: *"rode `brain_status` e me mostre o inventário do Brain"*. Devem aparecer as 4 ferramentas
(`brain_status`, `read_file`, `read_section`, `search_brain`) e a árvore de `Skills/`, `Docks/`, `ADRs/` e `Plans/`.
O roteiro completo para um agente configurar sozinho está em `brain-bootstrap.md`.

### Plugin do app do Claude

O app do Claude também pode registrar o MCP por plugin. O source está em `plugin/obsidian-brain/`: ele não empacota
conteúdo, só aponta para `${OBSIDIAN_BRAIN_ROOT}/mcp-server/index.js`. Para gerar o pacote no Windows:

```powershell
cd <BRAIN_ROOT>\plugin\obsidian-brain
Compress-Archive -Path .\.claude-plugin, .\.mcp.json, .\README.md -DestinationPath ..\obsidian-brain.zip -Force
Rename-Item ..\obsidian-brain.zip obsidian-brain.plugin -Force
```

Só é preciso reempacotar quando muda `mcp-server/index.js` (ferramentas ou schema). Skill, doc ou ADR novos chegam com
`git pull`; dependência nova pede `npm install` em `mcp-server/`.

---

## Antes de commitar

Este repositório vai para o GitHub. Em qualquer arquivo versionado (README, skill, doc, ADR, plano, template):

- Nada de chave, token, senha, certificado, conteúdo de `.env`, IP ou host real, e-mail ou caminho com nome de usuário
  (`C:\Users\<nome>`, `/home/<nome>`). Use placeholder: `<BRAIN_ROOT>`, `<SUA_CHAVE>`, `C:\caminho\...`.
- `mcp-config/mcp.external.template.json` fica só com placeholders. Copie para fora do repositório antes de preencher.
- Ficam fora do git: `tools/*.local.json`, `agente/openbot/**/*.local.md`, `.claude/settings.local.json`,
  `mcp-server/node_modules/` e o `data.json` do Local REST API.
- README e outros `.md` alterados por uma tarefa passam pela checagem de dados sensíveis do Alfa Centauri antes do
  resumo final; vale para o vault e para qualquer projeto.

## Regras para escrever skills

- Caminhos sempre relativos ao vault (ex.: `Skills/dev/skill-front.md`), nunca absolutos.
- Toda skill publicada para o OpenBot tem `description:` no frontmatter; quem recebe cada skill está em
  `agente/openbot/matriz-skills.json`.
- A skill define o padrão; os valores concretos de cada projeto (test runner, branches, deploy) vêm do "Perfil do
  projeto" no `AGENTS.md` dele. Em conflito, o projeto vence.
