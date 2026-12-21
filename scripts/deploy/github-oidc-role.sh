# shellcheck shell=bash
# Credenciales de AWS para un paso de GitHub Actions, sin secretos: el token OIDC de GitHub
# (pedido con curl, sin imprimirlo nunca) se cambia por las de un rol con
# `aws sts assume-role-with-web-identity`. Se carga con `source`, no se ejecuta:
#
#   source scripts/deploy/github-oidc-role.sh
#   assume_role_from_github "$DEPLOY_ROLE_ARN" "decoys-deploy-vpn-$GITHUB_RUN_ID-$GITHUB_RUN_ATTEMPT"
#
# Es el patrón del licenser (merabytes/sentra, scripts/deploy/github-oidc-role.sh), con la
# petición del token aquí mismo en vez de en otro script.
#
# Las credenciales duran una hora y solo viven en el entorno del shell que lo carga (y de sus
# hijos): ni en GITHUB_ENV ni en ficheros, así que cada paso que las necesita las pide de nuevo.
# El token va a la CLI por fichero (file://), no por la línea de comandos, donde otro proceso
# del runner lo vería con `ps`. Al final comprueba que la CLI usa ese rol y no otras
# credenciales del runner. Hace falta `permissions: id-token: write` en el job.

# Pide a GitHub un token OIDC con audiencia sts.amazonaws.com y lo deja en <fichero> (0600).
# El token dura unos 5 minutos: se pide justo antes de usarlo.
_github_oidc_token() (
  set -euo pipefail
  out=${1:?uso: _github_oidc_token <fichero>}
  if [ -z "${ACTIONS_ID_TOKEN_REQUEST_URL:-}" ] || [ -z "${ACTIONS_ID_TOKEN_REQUEST_TOKEN:-}" ]; then
    echo "github-oidc-role: este runner no ofrece tokens OIDC (¿falta permissions: id-token: write?)" >&2
    exit 1
  fi
  umask 077
  work=$(mktemp -d "${RUNNER_TEMP:-${TMPDIR:-/tmp}}/github-oidc.XXXXXX")
  trap 'rm -rf "$work"' EXIT
  # La cabecera va en un fichero (-H @fichero) y no en la línea de comandos, donde otro
  # proceso del runner la vería con `ps`.
  printf 'Authorization: bearer %s\n' "$ACTIONS_ID_TOKEN_REQUEST_TOKEN" >"$work/header"
  curl -sS --fail --retry 3 --retry-connrefused --max-time 30 \
    -H @"$work/header" -G --data-urlencode "audience=sts.amazonaws.com" \
    -o "$work/response" "$ACTIONS_ID_TOKEN_REQUEST_URL"
  jq -j '.value // empty' "$work/response" >"$out.new"
  if ! grep -Eq '^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$' "$out.new"; then
    rm -f "$out.new"
    echo "github-oidc-role: GitHub no ha devuelto un JWT" >&2
    exit 1
  fi
  mv -f "$out.new" "$out"
)

assume_role_from_github() {
  local role=${1:?uso: assume_role_from_github <rol> <sesion>}
  local session=${2:?uso: assume_role_from_github <rol> <sesion>}
  local jwt creds arn

  # Solo este rol: si algo falla, que la CLI no tire de otras credenciales (un perfil, las de
  # un contenedor o las de la instancia).
  unset AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN AWS_PROFILE \
    AWS_ROLE_ARN AWS_WEB_IDENTITY_TOKEN_FILE \
    AWS_CONTAINER_CREDENTIALS_RELATIVE_URI AWS_CONTAINER_CREDENTIALS_FULL_URI
  export AWS_EC2_METADATA_DISABLED=true AWS_PAGER=""

  jwt=$(umask 077 && mktemp "${RUNNER_TEMP:-${TMPDIR:-/tmp}}/github-oidc.XXXXXX")
  if ! _github_oidc_token "$jwt"; then
    rm -f "$jwt"
    return 1
  fi
  if ! creds=$(aws sts assume-role-with-web-identity \
    --role-arn "$role" --role-session-name "$session" --duration-seconds 3600 \
    --web-identity-token "file://$jwt" \
    --query 'Credentials.[AccessKeyId,SecretAccessKey,SessionToken]' --output text); then
    rm -f "$jwt"
    echo "github-oidc-role: STS no deja asumir $role con el token de este job (¿existe el rol? ¿el job corre en su environment?)" >&2
    return 1
  fi
  rm -f "$jwt"

  IFS=$'\t' read -r AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN <<<"$creds"
  if [ "${GITHUB_ACTIONS:-}" = true ]; then
    echo "::add-mask::$AWS_ACCESS_KEY_ID"
    echo "::add-mask::$AWS_SECRET_ACCESS_KEY"
    echo "::add-mask::$AWS_SESSION_TOKEN"
  fi
  export AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN

  arn=$(aws sts get-caller-identity --query Arn --output text)
  case "$arn" in
    *":assumed-role/${role##*/}/$session") ;;
    *)
      echo "github-oidc-role: la CLI no está usando $role (es $arn)" >&2
      return 1
      ;;
  esac
}
