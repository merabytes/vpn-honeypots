#!/usr/bin/env bash
# Comprueba un decoy desplegado en ECS por su ALB, el camino de un visitante (ALB → WAF →
# app), aunque el DNS del host apunte todavía a otro sitio:
#
#   scripts/deploy/check.sh <sitio>      # sitio: vpn | gp | outlook
#
# Busca el ALB desde la pila (servicio → target group → load balancer) y pide la página de
# logon con `curl --connect-to <host>:443:<ALB>:443`: el SNI y el Host son los del sitio, así
# que también se comprueba el certificado. Pasa si contesta 200, la página es la del decoy
# (check_text de sites.json) y la cabecera Server es la del original (server; null: ninguna).
# /healthz no sirve para esto: por el WAF contesta lo mismo que el original (302 o 404).
#
# Lo llama .github/workflows/deploy.yml después de rollout.sh. Variables: STACK_NAME,
# ECS_CLUSTER, ECS_SERVICE (como en rollout.sh) y ATTEMPTS (6, cada 10 s).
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

service_arn=$(aws cloudformation describe-stack-resources --stack-name "$stack" \
  --query "StackResources[?ResourceType=='AWS::ECS::Service'].PhysicalResourceId | [0]" --output text)
arn_path=${service_arn#*:service/}
cluster=${ECS_CLUSTER:-${arn_path%%/*}}
service=${ECS_SERVICE:-${arn_path#*/}}
tg=$(aws ecs describe-services --cluster "$cluster" --services "$service" \
  --query 'services[0].loadBalancers[0].targetGroupArn' --output text)
[[ $tg == arn:* ]] || fail "El servicio $service no tiene target group ($tg)."
lb=$(aws elbv2 describe-target-groups --target-group-arns "$tg" \
  --query 'TargetGroups[0].LoadBalancerArns[0]' --output text)
alb=$(aws elbv2 describe-load-balancers --load-balancer-arns "$lb" \
  --query 'LoadBalancers[0].DNSName' --output text)
echo "https://$host$path por el ALB $alb"

work=$(mktemp -d "${RUNNER_TEMP:-${TMPDIR:-/tmp}}/check.XXXXXX")
trap 'rm -rf "$work"' EXIT
code=000
for _ in $(seq 1 "${ATTEMPTS:-6}"); do
  code=$(curl -sS --max-time 15 --connect-to "$host:443:$alb:443" \
    -A "merabytes-decoys-deploy-check" -D "$work/headers" -o "$work/body" -w '%{http_code}' \
    "https://$host$path" || true)
  [ "$code" = 200 ] && break
  sleep 10
done
[ "$code" = 200 ] || fail "https://$host$path contesta $code por el ALB."
grep -qF -- "$text" "$work/body" || fail "https://$host$path contesta 200, pero no es la página del decoy (falta «$text»)."
got=$(tr -d '\r' <"$work/headers" | sed -n 's/^[Ss]erver: //p' | tail -1)
[ "$got" = "$server" ] || fail "La cabecera Server es «$got» y el decoy manda «$server»: ¿contesta otro?"
echo "Bien: 200, la página del decoy y Server «${server:-ninguna}»."
