#!/usr/bin/env bash
# Pone una imagen de un decoy en ECS: cambia SOLO el parámetro ImageTag de la pila del sitio
# (merabytes-site-<sitio>, de merabytes/merabytes-sites), con un change set sobre la plantilla
# que ya está desplegada (--use-previous-template) y el resto de parámetros como estén
# (UsePreviousValue). Espera a la pila y a que el servicio quede estable.
#
#   scripts/deploy/rollout.sh <sitio> <etiqueta>      # sitio: vpn | gp | outlook
#
# Lo llama .github/workflows/deploy.yml y vale igual a mano con credenciales de la cuenta
# 318257425368 (eu-central-1). La etiqueta tiene que estar ya en el ECR merabytes-sites/<sitio>.
# Es el rollout.sh del licenser (merabytes/sentra) para una pila por sitio.
#
# Antes de ejecutar el change set comprueba que solo toca la definición de tarea y el
# servicio. Cualquier otra cosa (un cambio de plantilla, de red, de roles) no es un cambio de
# imagen: se despliega site.yaml a mano y el change set se borra sin ejecutarse.
#
# Variables (con valor por defecto):
#   STACK_NAME         merabytes-site-<sitio>
#   ECS_CLUSTER        el del servicio de la pila (AWS::ECS::Service)
#   ECS_SERVICE        el servicio de la pila
#   CFN_EXEC_ROLE_ARN  arn:aws:iam::<cuenta>:role/merabytes-sites-cfn-exec
#   CHANGE_SET_PREFIX  site-deploy; el change set se llama <prefijo>-<sitio>-<sufijo>, que es
#                      lo único que el rol de GitHub puede crear y ejecutar
#   CHANGE_SET_SUFFIX  la fecha (UTC)
# Con GITHUB_OUTPUT deja previous_tag, change_set y result (updated | unchanged).
set -euo pipefail

site=${1:?uso: rollout.sh <sitio> <etiqueta>}
tag=${2:?uso: rollout.sh <sitio> <etiqueta>}
stack=${STACK_NAME:-merabytes-site-$site}
change_set="${CHANGE_SET_PREFIX:-site-deploy}-$site-${CHANGE_SET_SUFFIX:-$(date -u +%Y%m%d-%H%M%S)}"
export AWS_PAGER=""

fail() {
  if [ "${GITHUB_ACTIONS:-}" = true ]; then
    echo "::error title=Despliegue de $site::$*"
  else
    echo "rollout: $*" >&2
  fi
  exit 1
}

output() {
  if [ -n "${GITHUB_OUTPUT:-}" ]; then
    echo "$1=$2" >>"$GITHUB_OUTPUT"
  fi
}

[[ $site =~ ^[a-z0-9-]{1,32}$ ]] || fail "«$site» no es un nombre de sitio"
# El AllowedPattern de ImageTag de los sitios (el mismo que el del licenser).
[[ $tag =~ ^[A-Za-z0-9._-]{1,128}$ ]] || fail "«$tag» no es una etiqueta válida para ImageTag"
[[ $change_set =~ ^[A-Za-z][-A-Za-z0-9]{0,127}$ ]] || fail "«$change_set» no vale como nombre de change set"
exec_role=${CFN_EXEC_ROLE_ARN:-arn:aws:iam::$(aws sts get-caller-identity --query Account --output text):role/merabytes-sites-cfn-exec}

delete_change_set() {
  aws cloudformation delete-change-set --stack-name "$stack" --change-set-name "$change_set" || true
}

stack_json=$(aws cloudformation describe-stacks --stack-name "$stack" --query 'Stacks[0]' --output json)
status=$(jq -r '.StackStatus' <<<"$stack_json")
case "$status" in
  CREATE_COMPLETE | UPDATE_COMPLETE | UPDATE_ROLLBACK_COMPLETE) ;;
  *) fail "La pila $stack está en $status: no se despliega encima. Mírala antes." ;;
esac
previous=$(jq -r '.Parameters[]? | select(.ParameterKey == "ImageTag") | .ParameterValue' <<<"$stack_json")
[ -n "$previous" ] || fail "La pila $stack no tiene el parámetro ImageTag."
output previous_tag "$previous"
echo "Pila $stack ($status), ImageTag=$previous"

# El servicio y su cluster salen de la propia pila: el ARN de un servicio es
# arn:aws:ecs:<región>:<cuenta>:service/<cluster>/<servicio>.
service_arn=$(aws cloudformation describe-stack-resources --stack-name "$stack" \
  --query "StackResources[?ResourceType=='AWS::ECS::Service'].PhysicalResourceId | [0]" --output text)
arn_path=${service_arn#*:service/}
cluster=${ECS_CLUSTER:-${arn_path%%/*}}
service=${ECS_SERVICE:-${arn_path#*/}}
[ -n "$cluster" ] && [ -n "$service" ] && [ "$cluster" != "$arn_path" ] ||
  fail "No saco el cluster y el servicio de la pila $stack ($service_arn): dalos con ECS_CLUSTER y ECS_SERVICE."
echo "Servicio $service en el cluster $cluster"

if [ "$previous" = "$tag" ]; then
  echo "ImageTag ya es $tag: no hay nada que cambiar en la pila."
  output result unchanged
else
  # Todos los parámetros que tiene la pila: los que no se nombran volverían al valor por
  # defecto de la plantilla, no al que tienen.
  parameters=$(jq -c --arg tag "$tag" '[.Parameters[] |
    if .ParameterKey == "ImageTag" then {ParameterKey, ParameterValue: $tag}
    else {ParameterKey, UsePreviousValue: true} end]' <<<"$stack_json")

  echo "Change set $change_set: ImageTag $previous -> $tag"
  aws cloudformation create-change-set \
    --stack-name "$stack" --change-set-name "$change_set" --change-set-type UPDATE \
    --use-previous-template --parameters "$parameters" \
    --capabilities CAPABILITY_NAMED_IAM --role-arn "$exec_role" \
    --description "ImageTag $previous -> $tag${GITHUB_SHA:+ (commit $GITHUB_SHA)}" >/dev/null
  output change_set "$change_set"

  if ! aws cloudformation wait change-set-create-complete --stack-name "$stack" --change-set-name "$change_set"; then
    reason=$(aws cloudformation describe-change-set --stack-name "$stack" --change-set-name "$change_set" \
      --query StatusReason --output text 2>/dev/null || true)
    delete_change_set
    fail "El change set no se ha podido crear: ${reason:-sin motivo}"
  fi

  changes=$(aws cloudformation describe-change-set --stack-name "$stack" --change-set-name "$change_set" \
    --query 'Changes[].ResourceChange' --output json)
  jq -r '.[] | "  \(.Action) \(.LogicalResourceId) (\(.ResourceType))\(if .Replacement == "True" then ", reemplazo" else "" end)"' <<<"$changes"
  others=$(jq -r '[.[] | select(.ResourceType != "AWS::ECS::TaskDefinition" and .ResourceType != "AWS::ECS::Service")
    | .LogicalResourceId] | join(", ")' <<<"$changes")
  if [ -n "$others" ]; then
    delete_change_set
    fail "El change set toca más que la imagen ($others): eso es desplegar site.yaml a mano, no un cambio de imagen. Se ha borrado sin ejecutarlo."
  fi

  # Con el token, los eventos de esta actualización se distinguen de los de cualquier otra.
  aws cloudformation execute-change-set --stack-name "$stack" --change-set-name "$change_set" \
    --client-request-token "$change_set"
  echo "Ejecutando; CloudFormation espera a que ECS dé el servicio por estable..."
  if ! aws cloudformation wait stack-update-complete --stack-name "$stack"; then
    aws cloudformation describe-stack-events --stack-name "$stack" --max-items 200 --output json |
      jq -r --arg token "$change_set" '.StackEvents[]
        | select(.ClientRequestToken == $token and (.ResourceStatus | test("FAILED")))
        | "  \(.LogicalResourceId): \(.ResourceStatus) \(.ResourceStatusReason // "")"' >&2 || true
    final=$(aws cloudformation describe-stacks --stack-name "$stack" --query 'Stacks[0].StackStatus' --output text || true)
    fail "La actualización no ha terminado bien: la pila está en ${final:-?}. Si ha vuelto atrás, sigue con ImageTag=$previous."
  fi
  output result updated
fi

# CloudFormation ya ha esperado al servicio; esto lo confirma desde ECS.
aws ecs wait services-stable --cluster "$cluster" --services "$service"
# shellcheck disable=SC2016 # las comillas invertidas son de JMESPath, no del shell
primary=$(aws ecs describe-services --cluster "$cluster" --services "$service" \
  --query 'services[0].deployments[?status==`PRIMARY`] | [0].[rolloutState, runningCount, desiredCount]' --output text)
read -r rollout running desired <<<"$primary"
echo "Servicio $service: despliegue $rollout, $running de $desired tareas en marcha"
[ "$rollout" = COMPLETED ] || fail "El despliegue del servicio está en $rollout, no en COMPLETED."
[ "$running" = "$desired" ] || fail "Hay $running tareas en marcha de $desired."

now=$(aws cloudformation describe-stacks --stack-name "$stack" \
  --query "Stacks[0].Parameters[?ParameterKey=='ImageTag'].ParameterValue | [0]" --output text)
[ "$now" = "$tag" ] || fail "La pila ha quedado con ImageTag=$now, no con $tag."
echo "Hecho: $stack con ImageTag=$tag."
