#!/usr/bin/env bash
# Comprueba un decoy desplegado en ECS por su ALB, el camino de un visitante (ALB → WAF →
# app), aunque el DNS del host apunte todavía a otro sitio:
#
#   scripts/deploy/check.sh <sitio>      # sitio: vpn | gp | outlook
#
# Pide la página de logon con `curl --connect-to <host>:443:<ALB>:443`: el SNI y el Host son
# los del sitio, así que también se comprueba el certificado. Pasa si contesta 200, la página
# es la del decoy (check_text de sites.json) y la cabecera Server es la del original (server;
# null: ninguna). /healthz no sirve para esto: por el WAF contesta lo mismo que el original
# (302 o 404).
#
# El nombre del ALB, por orden: ALB_DNS si se da a mano, la salida AlbDnsName de la pila del
# sitio si la tiene, o la exportación merabytes-sites-AlbDnsName de shared.yaml (el rol de
# despliegue puede leerla con cloudformation:ListExports). Sin ninguno va por el DNS público,
# que hasta moverlo en GoDaddy lleva a Vercel: la cabecera Server lo delata y la comprobación
# falla.
#
# Lo llama .github/workflows/deploy.yml después de rollout.sh. Variables: STACK_NAME, ALB_DNS
# y ATTEMPTS (6, cada 10 s).
set -euo pipefail

site=${1:?uso: check.sh <sitio>}
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
export AWS_PAGER=""

fail() {
  if [ "${GITHUB_ACTIONS:-}" = true ]; then
    echo "::error title=Comprobación de $site::$*"
  else
    echo "check: $*" >&2
  fi
  exit 1
}

entry=$(jq -ce --arg s "$site" '.[] | select(.site == $s)' "$here/sites.json") ||
  fail "«$site» no está en scripts/deploy/sites.json"
host=$(jq -r '.host' <<<"$entry")
path=$(jq -r '.check_path' <<<"$entry")
text=$(jq -r '.check_text' <<<"$entry")
server=$(jq -r '.server // ""' <<<"$entry")
stack=${STACK_NAME:-merabytes-site-$site}

alb=${ALB_DNS:-}
if [ -z "$alb" ]; then
  alb=$(aws cloudformation describe-stacks --stack-name "$stack" \
    --query "Stacks[0].Outputs[?OutputKey=='AlbDnsName'].OutputValue | [0]" --output text)
  [[ $alb == None ]] && alb=""
fi
if [ -z "$alb" ]; then
  # Un rol sin ListExports no rompe la comprobación: se avisa abajo y se va por el DNS.
  alb=$(aws cloudformation list-exports \
    --query "Exports[?Name=='merabytes-sites-AlbDnsName'].Value | [0]" --output text 2>/dev/null || true)
  [[ $alb == None ]] && alb=""
fi
connect=()
if [ -n "$alb" ]; then
  connect=(--connect-to "$host:443:$alb:443")
  echo "https://$host$path por el ALB $alb"
else
  echo "::warning title=Sin ALB::No hay ALB_DNS, ni salida AlbDnsName en $stack, ni se puede leer la exportación merabytes-sites-AlbDnsName: se va por el DNS público de $host."
fi

work=$(mktemp -d "${RUNNER_TEMP:-${TMPDIR:-/tmp}}/check.XXXXXX")
trap 'rm -rf "$work"' EXIT
code=000
for _ in $(seq 1 "${ATTEMPTS:-6}"); do
  code=$(curl -sS --max-time 15 ${connect[@]+"${connect[@]}"} \
    -A "merabytes-decoys-deploy-check" -D "$work/headers" -o "$work/body" -w '%{http_code}' \
    "https://$host$path" || true)
  [ "$code" = 200 ] && break
  sleep 10
done
[ "$code" = 200 ] || fail "https://$host$path contesta $code."
grep -qF -- "$text" "$work/body" || fail "https://$host$path contesta 200, pero no es la página del decoy (falta «$text»)."
got=$(tr -d '\r' <"$work/headers" | sed -n 's/^[Ss]erver: //p' | tail -1)
[ "$got" = "$server" ] || fail "La cabecera Server es «$got» y el decoy manda «$server»: ¿contesta otro?"
echo "Bien: 200, la página del decoy y Server «${server:-ninguna}»."
