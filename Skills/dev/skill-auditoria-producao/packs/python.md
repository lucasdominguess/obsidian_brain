# Pack Python (Django, Flask, FastAPI, scripts)

Acrescenta ao `geral.md`.

## Comandos (allowlist)
Nada que grave no projeto: sem `py_compile` (gera `.pyc`), sem cache de linter dentro do repositório.
```
python --version
python -I -c "import ast,sys;[ast.parse(open(f,encoding='utf-8').read(),f) for f in sys.argv[1:]];print('ok')" <arquivos.py>   # sintaxe, sem gravar
```
Só se a ferramenta já estiver instalada:
```
ruff check --no-cache <repo>
bandit -r <repo> -q -f txt -x <repo>/.venv,<repo>/venv,<repo>/tests
pip-audit --no-deps --disable-pip -r <repo>/requirements.txt      # só com requirements fixados (==); consulta o PyPI
mypy --cache-dir <pasta-pessoal>/auditoria/tmp/mypy <pacote>           # só se o projeto já usa mypy
```
Dependências sem pip-audit: `varredura.py dependencias` (osv-scanner lê `requirements*.txt`, `poetry.lock`, `Pipfile.lock`, `uv.lock`).

Django: `python manage.py check --deploy` só se o ambiente local estiver configurado e não apontar para produção (inicializa as configurações do projeto). Senão, leia `settings*.py`.

Testes (`pytest`) só sob a regra 3.2 da skill, com `-p no:cacheprovider` e `PYTHONDONTWRITEBYTECODE=1`, e só se a configuração de teste forçar banco de teste.

## Mapa rápido
- Versão do Python (`pyproject.toml`, `.python-version`, `runtime.txt`, Dockerfile) e do framework no lockfile.
- Django: `urls.py`, `views.py`, `settings*.py`, `middleware`, DRF (`viewsets`, `permission_classes`, `serializers`).
- Flask: `@app.route`/blueprints, `before_request`, extensões de login.
- FastAPI: routers, `Depends`, `response_model`, middlewares.
- Scripts e jobs: Celery, RQ, APScheduler, cron, scripts em `tools/`/`scripts/`.

## SEC
- **Django:** `DEBUG = True`, `SECRET_KEY` no código, `ALLOWED_HOSTS = ['*']`, `@csrf_exempt`, `CSRF_TRUSTED_ORIGINS` amplo, `SECURE_SSL_REDIRECT`/`SESSION_COOKIE_SECURE`/`CSRF_COOKIE_SECURE` falsos, `X_FRAME_OPTIONS` ausente; `raw()`, `extra()`, `RawSQL`, `cursor.execute(f"...")`; `mark_safe`, `|safe`, `{% autoescape off %}`.
- **IDOR (Django/DRF):** `Model.objects.get(pk=pk)` sem `owner=request.user` ou filtro de tenant; `get_queryset` que não filtra; `permission_classes` padrão `AllowAny` (`DEFAULT_PERMISSION_CLASSES`).
- **DRF:** serializer com `fields = '__all__'` (expõe e aceita campos demais); `read_only_fields` faltando para dono, papel, status; `depth` expondo relações.
- **Flask:** `app.run(debug=True)` ou `FLASK_DEBUG` em produção (console do Werkzeug = execução de código); `SECRET_KEY` fixa; `render_template_string` com dado do usuário; `send_file`/`send_from_directory` com caminho do request; Jinja2 com `autoescape=False`.
- **FastAPI:** rota sem `Depends` de autenticação; resposta sem `response_model` (vaza campos do ORM); CORS `allow_origins=["*"]` com `allow_credentials=True`.
- **Geral:** `subprocess` com `shell=True` ou `os.system`/`os.popen` com variável; `pickle`/`marshal`/`shelve` com dado externo; `yaml.load` sem `SafeLoader`; `eval`/`exec`; `tempfile.mktemp`; `random` para token (use `secrets`); `hashlib.md5`/`sha1` para senha; `requests` com `verify=False` ou sem `timeout`; URL do usuário em `requests.get` (SSRF); `xml.etree`/`lxml` com entidades externas (prefira `defusedxml`); `zipfile`/`tarfile.extractall` sem checar caminho (path traversal; `filter='data'` no Python 3.12+).
- **SQLAlchemy:** `text(f"...")` ou `.execute("..." % x)`; parâmetro ligado (`text("... :id")`, `bindparams`) é seguro.
- **Logs e prints:** credencial, token ou dado pessoal em `logging`/`print`; credencial passada em argumento de linha de comando.

## DB
- Dinheiro em `float`: use `Decimal` (e `DecimalField`/`Numeric`); `round()` do Python arredonda para o par (banker's rounding): confira se é o esperado; use `quantize` com `ROUND_HALF_UP` quando a regra pedir.
- Datas ingênuas: `datetime.now()`/`utcnow()` sem fuso misturadas com datas com fuso; Django com `USE_TZ = False`; use `django.utils.timezone.now()` ou `zoneinfo`.
- Django: migrations com `RunSQL`/`RunPython` destrutivos sem reverso; `on_delete=models.CASCADE` em dado fiscal ou financeiro; N+1 sem `select_related`/`prefetch_related`; `select_for_update()` ausente em saldo e estado; `get_or_create` sem índice único.
- pandas: tipo de coluna inferido (CPF, CEP e códigos perdendo zeros à esquerda; datas em formato errado); `read_csv` de URL; `to_sql` com `if_exists='replace'`.

## BUG
- Default mutável em função (`def f(x=[])`).
- Exceção engolida (`except: pass`, `except Exception: pass`) em caminho crítico.
- Comparação de `float` com `==`; divisão inteira × real.
- Tarefas Celery sem idempotência com `acks_late`/tentativas; agendamento duplicado em vários workers.
- Fuso no agendamento (cron em UTC × horário do negócio).

## OPS
- Servidor de desenvolvimento em produção (`runserver`, `flask run`, `uvicorn --reload`); `gunicorn`/`uvicorn` sem limite de workers e de timeout.
- Configuração por variável de ambiente sem falha rápida (`os.getenv('X', 'padrão-inseguro')`).
- Arquivos estáticos e de mídia servidos pela aplicação em produção; `MEDIA_ROOT` público com arquivo privado.
- Dependências sem versão fixada e sem lockfile; imagem Docker com `pip install` sem `--no-cache-dir` e sem usuário não root.

## DEP
- `pip-audit` ou osv-scanner; Python fora de suporte (fim de vida); pacotes abandonados; `requirements.txt` sem `==` e sem hashes.

## QA
- `pytest` com testes de autorização (outro usuário recebe 403/404) e de cálculos; fixtures com dado real; `ruff`/`flake8`, `mypy` e `bandit` no CI.
