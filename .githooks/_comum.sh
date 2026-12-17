# Funções dos hooks do vault. Lido pelos hooks; não é um hook.
# Ativar neste clone (uma vez): git config core.hooksPath .githooks

# Caminhos que mudam o que os destinos recebem.
RELEVANTE='^(Agentes/|Skills/|Destinos/|tools/publicar\.py|tools/publicador/)'
PASTAS="Agentes Skills Destinos tools/publicar.py tools/publicador"

# Primeiro Python que de fato roda (no Windows, python3 pode ser o atalho da Microsoft Store).
achar_python() {
  for c in python "py -3" python3; do
    if $c --version >/dev/null 2>&1; then
      echo "$c"
      return 0
    fi
  done
  return 1
}

# Lê nomes de arquivo na entrada; se algum for relevante, publica nos destinos. Nunca falha o git.
publicar_se_relevante() {
  hook="$1"
  grep -Eq "$RELEVANTE" || return 0
  if [ -n "$VAULT_SEM_PUBLICAR" ]; then
    echo "$hook: VAULT_SEM_PUBLICAR definido; não publiquei."
    return 0
  fi
  # Só publica o que está commitado: rascunho no disco não vai para os agentes.
  if ! git diff --quiet HEAD -- $PASTAS || [ -n "$(git ls-files --others --exclude-standard -- $PASTAS)" ]; then
    echo "$hook: há mudança não commitada em Agentes/, Skills/, Destinos/ ou tools/; não publiquei."
    echo "$hook: commite ou descarte e rode: python tools/publicar.py"
    return 0
  fi
  PY=$(achar_python) || { echo "$hook: Python não encontrado; não publiquei."; return 0; }
  echo "$hook: publicando o time (tools/publicar.py)..."
  $PY tools/publicar.py
  case $? in
    0) ;;
    3) echo "$hook: destino adiado (veja ADIADO acima). Rode python tools/publicar.py quando a tarefa terminar." ;;
    *) echo "$hook: a publicação falhou (veja acima). Corrija e rode python tools/publicar.py." ;;
  esac
  return 0
}
