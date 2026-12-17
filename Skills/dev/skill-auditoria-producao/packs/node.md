# Pack Node.js e front-end JavaScript/TypeScript

Acrescenta ao `geral.md`. Vale para back-end Node (Express, Fastify, NestJS, Next.js) e para front-end SPA (Vite, React, Vue, Angular, Nuxt).

## Comandos (allowlist)
Nunca `npx` (baixa e executa pacote), nunca `npm install`/`ci`, nunca scripts do `package.json` fora da regra de testes.
```
node -v
npm -v
npm ls --omit=dev --depth=0 --prefix <repo>                 # o que está instalado (drift), se node_modules existir
npm audit --package-lock-only --json --prefix <repo>        # consulta o registro; só nome e versão
npm outdated --json --prefix <repo>
```
Só se já estiverem em `<repo>/node_modules/.bin` e configurados no projeto (rode com o diretório atual = `<repo>`):
```
node_modules/.bin/tsc --noEmit --incremental false -p .     # tipos, sem gravar
node_modules/.bin/eslint . --max-warnings=-1                # sem --fix, sem --cache
```
Yarn/pnpm: `yarn npm audit --json` (Berry) ou `pnpm audit --json`, se forem o gerenciador do projeto. Sem lockfile: "não auditável" nas Limitações.

Testes (`npm test` e afins executam scripts do projeto) só sob a regra 3.2 da skill e se a configuração de teste isolar banco e rede.

## Mapa rápido
- Versões: `engines` do `package.json`, `.nvmrc`, Dockerfile; framework no lockfile.
- Rotas: Express/Fastify (`app.get`, routers), NestJS (controllers, guards), Next.js (`app/**/route.ts`, `pages/api/**`, server actions `"use server"`, `middleware.ts`).
- Front-end: `src/`, variáveis públicas (`.env*` com prefixo público), cliente HTTP, armazenamento de token.

## SEC (back-end)
- **Express/Fastify:** sem `helmet` ou cabeçalhos equivalentes; `cors({ origin: '*', credentials: true })` ou `origin` refletido sem lista; `express.json()` sem `limit`; sem limite de taxa em login e rotas públicas; handler de erro devolvendo `err.stack`; `app.set('trust proxy', true)` sem necessidade; `express.static` apontando para pasta com código ou `.env`; `res.sendFile`/`fs.readFile` com caminho do request.
- **Autenticação:** `jwt.decode` no lugar de `jwt.verify`; `verify` sem `algorithms`; sem `expiresIn`; segredo fixo ou fraco; cookie sem `httpOnly`, `secure`, `sameSite`; senha com `crypto.createHash('md5'|'sha1')` em vez de `bcrypt`/`argon2`; comparação de token com `===` (use `crypto.timingSafeEqual`).
- **NestJS:** controller sem `@UseGuards` onde deveria; `ValidationPipe` sem `whitelist: true` e `forbidNonWhitelisted` (mass assignment).
- **Injeção:** SQL com template string (`pool.query(\`... ${id}\`)`, `mysql2`, `pg`); Sequelize `literal`/`query` com interpolação; Knex `raw`/`whereRaw` com interpolação; Prisma `$queryRawUnsafe`/`$executeRawUnsafe` (o `$queryRaw` com template marcado é seguro); MongoDB/Mongoose com objeto do `req.body` direto no filtro (`{ $ne: null }`); `child_process.exec`/`execSync` com variável (use `execFile` com lista de argumentos); `eval`, `new Function`, `vm.runIn*`.
- **Prototype pollution:** merge recursivo próprio ou `lodash.merge`/`defaultsDeep` antigos com JSON do usuário (chave `__proto__`, `constructor`).
- **SSRF:** `fetch`/`axios`/`got` com URL do usuário; seguir redirecionamento sem checar destino.
- **ReDoS:** regex com quantificadores aninhados aplicada a entrada do usuário.
- **Upload:** `multer` sem `limits` e sem `fileFilter`; arquivo salvo com nome do cliente.
- **Next.js:** segredo em `NEXT_PUBLIC_*`; route handler ou server action sem checar sessão e papel; `middleware.ts` com `matcher` que deixa rotas de fora; `getServerSideProps`/server component devolvendo segredo ou dado de outro usuário para o cliente; `images.remotePatterns` com curinga amplo; `dangerouslySetInnerHTML`.
- **Supabase JS:** `service_role`/`sb_secret_` no cliente; tabela exposta sem RLS (combine com a seção "Supabase / Postgres" da skill-varredura-seguranca).

## SEC (front-end)
- Tudo com prefixo público vai para o navegador: `VITE_`, `NEXT_PUBLIC_`, `REACT_APP_`, `NUXT_PUBLIC_`, `PUBLIC_`, `EXPO_PUBLIC_`. Segredo com esse prefixo é exposição.
- Token de sessão em `localStorage`/`sessionStorage` (qualquer XSS rouba); permissão checada só para esconder botão, sem a API checar.
- `innerHTML`, `insertAdjacentHTML`, `v-html`, `dangerouslySetInnerHTML`, `bypassSecurityTrust*` com dado externo; markdown renderizado sem sanitizador (DOMPurify).
- Source maps publicados em produção (`build.sourcemap: true`, `productionBrowserSourceMaps`); `console.log` de dado pessoal.
- `postMessage` sem checar `origin`; `window.open` sem `noopener`.

## DB e BUG
- Dinheiro em `Number` (ponto flutuante): some em centavos inteiros ou use biblioteca decimal; `toFixed` arredonda de forma inconsistente para exibição de cálculo.
- Datas: `new Date('2026-01-31')` é lido como UTC e pode mostrar o dia anterior no Brasil; `toISOString()` converte para UTC; meses começam em 0; somar dias com milissegundos ignora horário de verão. Confira a biblioteca usada (date-fns, dayjs, Luxon, Temporal).
- `Promise` sem `await` em caminho crítico (erro engolido); `forEach` com `async` (não espera); `catch` vazio.
- `parseInt` sem base; comparação com `==`; `Number('')` vira `0`.
- ORM: N+1 em loop de `await`; transação ausente em operação multi-tabela; unicidade só por checagem prévia.

## OPS
- `NODE_ENV` diferente de `production` em produção (Express mostra stack trace; React em modo desenvolvimento).
- Processo único sem gerenciador (pm2, systemd, contêiner com reinício); sem tratamento de `unhandledRejection`; sem desligamento gracioso.
- Variáveis obrigatórias sem validação na subida (ex.: schema com zod/envalid).
- Dockerfile: `npm install` em vez de `npm ci`; imagem como root; `node_modules` de desenvolvimento na imagem final.

## DEP
- `npm audit` no lockfile; `npm ls` para drift; scripts `preinstall`/`postinstall` de dependências recentes; pacote com nome parecido com famoso; dependência em `dependencies` que deveria ser `devDependencies` (vai para produção e para o bundle).
- Node fora de suporte (versões ímpares e pares com fim de vida).

## QA
- Testes de autorização na API (outro usuário recebe 403/404) e de cálculos; TypeScript em modo `strict`; ESLint com regras de segurança; CI rodando testes, tipos, lint e auditoria.
