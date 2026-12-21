# VPN honeypots

Clones 1:1 de portales VPN que se sirven estáticos y capturan las credenciales
que les llegan. Cada carpeta es autónoma: se puede copiar a un servidor y
levantar ahí sin dependencias del resto.

| Carpeta | Qué clona | Puerto dev | Tests |
| --- | --- | --- | --- |
| [`citrix-gateway/`](citrix-gateway/) | NetScaler Gateway / Citrix Gateway (Receiver for Web) | 8443 | 76 |
| [`globalprotect/`](globalprotect/) | Palo Alto GlobalProtect (portal PAN-OS) | 8444 | 60 |
| [`exchange-owa/`](exchange-owa/) | Microsoft Exchange / Outlook Web App (OWA + ECP + servicios) | 8445 | 47 |

## Desplegados en AWS (ECS Fargate)

Los tres van a ECS Fargate en la cuenta `318257425368` (eu-central-1), uno por
sitio y cada tarea con el WAF de Sentra delante, en modo **monitor**: lo registra
todo en Search → Web y no bloquea nada, porque los escáneres tienen que llegar.
La infraestructura compartida (ECR, cluster, ALB, una pila por sitio) es la de
[merabytes/merabytes-sites](https://github.com/merabytes/merabytes-sites). El DNS
sigue en GoDaddy.

| Carpeta | Sitio | Host | ECR | Pila |
| --- | --- | --- | --- | --- |
| `citrix-gateway/` | `vpn` | vpn.merabytes.com | `merabytes-sites/vpn` | `merabytes-site-vpn` |
| `globalprotect/` | `gp` | gp.merabytes.com | `merabytes-sites/gp` | `merabytes-site-gp` |
| `exchange-owa/` | `outlook` | outlook.merabytes.com | `merabytes-sites/outlook` | `merabytes-site-outlook` |

```
visitante ─► ALB (TLS) ─► tarea: sentra-waf :8092 ─► app 127.0.0.1:8080 (uvicorn)
```

**Cómo se despliega.** `.github/workflows/deploy.yml`, en cada push a `main` que
cambie lo que entra en la imagen de algún sitio (`Dockerfile`, `app.py`, `asgi.py`,
`requirements.txt`, `static_cache/`; un README o los tests no), construye la imagen
arm64 solo de esos sitios, con la etiqueta del commit (7 caracteres), la
sube a su ECR y cambia **solo** el parámetro `ImageTag` de su pila con un change set
(`scripts/deploy/rollout.sh`). Espera a que ECS quede estable y pide la página de
logon por el ALB con el SNI del host (`scripts/deploy/check.sh`), así que comprueba
ECS aunque el DNS apunte aún a otro sitio. Lanzado a mano (`workflow_dispatch`)
despliega los tres, o el que diga `site`.

**Volver atrás**, sin construir nada: `gh workflow run deploy.yml --ref main -f
site=vpn -f image_tag=<etiqueta anterior>` (el resumen de cada despliegue trae la
línea exacta).

**Sin secretos.** Cada job cambia el token OIDC de GitHub por credenciales del rol
de su sitio, `merabytes-sites/merabytes-site-<sitio>-github-deploy`
(`scripts/deploy/github-oidc-role.sh`), y `rollout.sh` pasa a CloudFormation
`merabytes-sites/merabytes-site-<sitio>-cfn-exec`. Son los de `iam/github-deploy.yaml`
de merabytes-sites: los tres confían solo en el environment `decoys-deploy` de este
repo, y cada uno solo sube su imagen, crea y ejecuta change sets `<sitio>-deploy-*`
en su pila y mira su servicio. Sin acciones de terceros: `actions/checkout` fijada
por SHA y shell propio.

Para la comprobación, el workflow necesita el nombre del ALB: la variable del repo
`SITES_ALB_DNS` (la exportación `merabytes-sites-AlbDnsName`, que el rol no puede
leer), o una salida `AlbDnsName` en la pila del sitio, que gana si existe. Sin
ninguna de las dos, `check.sh` va por el DNS público, y hasta mover el DNS contesta
Vercel y falla.

```bash
gh variable set SITES_ALB_DNS -R merabytes/vpn-honeypots --body "$ALB"
```

Antes de que el workflow llegue a `main` tienen que existir, en este orden:

1. El environment `decoys-deploy` en este repo, **solo para `main`** (si no existe,
   GitHub lo crea sin reglas al primer run, y cualquier rama podría asumir los roles):

   ```bash
   gh api -X PUT repos/merabytes/vpn-honeypots/environments/decoys-deploy \
     --input - <<<'{"deployment_branch_policy":{"protected_branches":false,"custom_branch_policies":true}}'
   gh api -X POST repos/merabytes/vpn-honeypots/environments/decoys-deploy/deployment-branch-policies \
     -f name=main -f type=branch
   ```

2. Los roles de los tres sitios (`iam/apply.sh vpn gp outlook` en merabytes-sites) y
   sus ECR (`registry.yaml`), el cluster y el ALB con el certificado para los tres
   hosts (`shared.yaml`).
3. Las pilas `merabytes-site-{vpn,gp,outlook}` (`site.yaml`, runbook de
   merabytes-sites, con `WafMode=monitor` y el `AppPort` y `AppHealthPath` por
   defecto: `8080` y `/`, que en los tres contesta 302). Una pila no se puede crear
   sin una imagen en su ECR: el primer run sube la imagen y falla en «Desplegar»
   diciendo con qué `ImageTag` crearla; con la pila creada, se relanza.

**Qué registran y dónde.** Cada petición (`event: request`) y cada captura
(`event: CREDENTIAL_CAPTURE`, con usuario, contraseña y cuerpo)
salen por stdout como una línea JSON: en ECS van al log group de la tarea en
CloudWatch. El contenedor no escribe en disco (`HONEYPOT_LOG_FILES=0`). La `ip` de
cada evento es la del visitante: la app solo cree a `X-Forwarded-For` cuando conecta
el WAF de la tarea (127.0.0.1), y toma la dirección de más a la derecha, la que el
WAF resolvió detrás del ALB; lo de la izquierda lo escribe quien quiera. Además, el
WAF manda su propio log de cada petición a Search → Web.

**`/healthz`** contesta `200 ok` solo sin `X-Forwarded-For`, es decir, a quien
pregunte desde dentro del contenedor o de la tarea (el `HEALTHCHECK` de la imagen y
la prueba del workflow antes de subirla; `site.yaml` no le pone comprobación a la
app: el ALB mira el `/readyz` del WAF). Lo que llega por el WAF lo lleva siempre, así
que para un visitante `/healthz` es lo que en el original (302 en el Citrix, 404 en
los otros dos).

**Lo que cambia respecto a Vercel**, todo hacia el original: la cabecera `Server`
vuelve a ser la del decoy (`Apache`, ninguna, `Microsoft-IIS/10.0`) en vez de
`Vercel`; desaparecen `X-Vercel-*`, `Age` y el `Cache-Control`/HSTS que Vercel pone
por defecto; Vercel juntaba las `WWW-Authenticate` repetidas de Exchange en una
sola (la última) y reescribía el `Cache-Control` del Citrix con espacios.

**Lo que se pierde:** la geolocalización de cada captura (`geo`). ip-api.com gratis
solo va por HTTP y las tareas de merabytes-sites solo salen por 443, así que la
imagen la apaga (`GEOIP_ENABLED=0`): encendida, cada captura tardaría 4 s en
contestar y se quedaría igual sin `geo`. La IP va en cada evento. Para recuperarla
hace falta salida por el 80 para los decoys o un servicio de geo por HTTPS.

## Desplegados en Vercel (hasta mover el DNS)

| Honeypot | URL |
| --- | --- |
| Citrix Gateway | <https://vpns-citrix-gateway-xavis-projects-d1fc3ed1.vercel.app/> |
| GlobalProtect | <https://vpns-globalprotect-xavis-projects-d1fc3ed1.vercel.app/> |
| Exchange / OWA | *(pendiente de crear el proyecto `vpns-exchange-owa` en Vercel)* |

Los proyectos de Vercel apuntan a este repo, cada uno con su carpeta como
*Root Directory* (`citrix-gateway`, `globalprotect` y `exchange-owa`), así que
**un push a `main` los despliega todos**. Para que la conexión funcione, la
GitHub App de
Vercel necesita acceso a este repositorio (GitHub → Settings → GitHub Apps →
Vercel → Repository access). El repo sólo contiene lo que debe viajar —los logs
de capturas están en el `.gitignore`—, que es lo que hace segura esa vía.

Cuando el DNS apunte a ECS, hay que desconectar los tres proyectos del repo (o
borrarlos): si no, cada push a `main` los sigue desplegando.

Cada carpeta trae además un `deploy.sh` para desplegar a mano. Ese sí monta un
directorio temporal con lista blanca, porque Vercel mete el directorio entero
dentro de la función y en una carpeta de trabajo local pueden estar
`honeypot.log`/`creds.log` (con credenciales de verdad) y el `.env.local` que
deja el CLI.

Las capturas en Vercel se avisan por Telegram, porque el disco allí es efímero:
debajo está el paso a paso para montar el bot, el grupo y el topic.

## Alertas de Telegram (bot, grupo y topic)

Cada credencial capturada sale en el momento hacia un grupo de Telegram y, si el
grupo es de tipo foro, hacia un topic concreto. Es la única vía de captura en
Vercel —allí el disco es efímero— y el aviso cómodo cuando lo sirves tú.

### 1. El bot

Habla con [@BotFather](https://t.me/BotFather), `/newbot`, y guarda el token que
te devuelve (`123456789:AA…`). Ese es el `TELEGRAM_BOT_TOKEN`.

### 2. El grupo (y el topic)

Crea el grupo, actívale los *Topics* si quieres separar el ruido de cada
honeypot, y **añade el bot al grupo**. Si es de tipo foro, crea el topic donde
quieras las alertas (por ejemplo `Credenciales`).

### 3. El id del grupo

Manda un mensaje en el grupo mencionando al bot (`@tu_bot`) para que Telegram le
entregue el update, y pregúntale a la API:

```bash
curl -s "https://api.telegram.org/bot<TOKEN>/getUpdates" \
  | jq '.result[].message.chat | {id, title, type}'
```

El `id` de un grupo es negativo (`-1001234567890`). Ese es el
`TELEGRAM_CHAT_ID`.

### 4. El id del topic

Con el topic ya creado, escribe **dentro del topic** mencionando al bot y vuelve
a mirar los updates:

```bash
curl -s "https://api.telegram.org/bot<TOKEN>/getUpdates" \
  | jq '.result[].message | select(.is_topic_message) | {message_thread_id, text}'
```

Ese `message_thread_id` es el `TELEGRAM_TOPIC_ID`. También es el último número
del enlace de un mensaje del topic: `t.me/c/<grupo>/<topic>`.

### 5. Probarlo antes de fiarse

```bash
curl -s -X POST "https://api.telegram.org/bot<TOKEN>/sendMessage" \
  -d chat_id=<CHAT_ID> -d message_thread_id=<TOPIC_ID> \
  -d text="prueba de alertas" | jq '{ok, description}'
```

Si devuelve `ok: true`, el honeypot también podrá.

### 6. Configurarlo

En un servidor, exporta las tres antes de arrancar:

```bash
export TELEGRAM_BOT_TOKEN=123456789:AA...
export TELEGRAM_CHAT_ID=-1001234567890
export TELEGRAM_TOPIC_ID=42
bash run.sh
```

En Vercel (y después redespliega: la función lee las variables al arrancar):

```bash
cd globalprotect        # y lo mismo en citrix-gateway
vercel env add TELEGRAM_BOT_TOKEN production
vercel env add TELEGRAM_CHAT_ID production
vercel env add TELEGRAM_TOPIC_ID production
./deploy.sh
```

También se aceptan los nombres cortos `TG_TOKEN`, `TG_CHAT_ID` y `TG_TOPIC_ID`.

### Qué llega

```
🎣 CREDENTIAL CAPTURED (GlobalProtect)
━━━━━━━━━━━━━━━━━━━━━━
👤 User: ana.lopez
🔑 Pass: …
🌐 IP: 203.0.113.7
🌍 Geo: Madrid, Spain (ES)
🏢 Org: Telefonica de Espana
🖥 UA: Mozilla/5.0 (Windows NT 10.0; Win64; x64) …
📍 Path: /global-protect/login.esp
🕐 TS: 2026-10-02 11:22:01 UTC
```

El envío es **síncrono** (con 5 s de timeout) a propósito: en serverless un hilo
en segundo plano puede morir al terminar la respuesta, y perder una captura es
lo peor que le puede pasar a un honeypot. Si Telegram lo rechaza —topic
equivocado, bot fuera del grupo, token caducado— el motivo queda en el log:
`[TG] Telegram rechazó el mensaje: <descripción>`.

## Cómo funciona cualquiera de ellos

1. `download.py` captura el portal real en `static_cache/` (HTML, CSS, JS,
   fuentes, imágenes y los endpoints que consulta el cliente). El host capturado
   se guarda como el marcador `{{HOST}}`, así que la copia no lleva la identidad
   de nadie.
2. `app.py` sirve esa copia replicando la estructura de URLs, los códigos de
   estado y las cabeceras del original, reescribe `{{HOST}}` al host de cada
   petición y guarda las credenciales.
3. `run.sh` monta el entorno (`venv` + `requirements.txt`) y arranca la app.

```bash
cd globalprotect
bash run.sh --dev      # levanta en :8444
bash run.sh            # producción en :443
```

## Convenciones

- **Nada de marca**: ni el código ni lo servido llevan el nombre del cliente del
  que se capturó. Lo único que lo menciona es `_meta.json`, que es el registro
  de la captura.
- **Sin proxy**: cero tráfico hacia el sistema original en tiempo de ejecución.
- **Mismo servidor en dev y en producción**: uvicorn con `--no-server-header` y
  `--no-date-header`, y el puente WSGI→ASGI de `a2wsgi` (el de asgiref revienta
  la segunda petición de cada conexión keep-alive). Las cabeceras `Server` y
  `Date` las pone `app.py` con la grafía del original.
- **Cada uno con su suite**: `.venv/bin/python test_e2e.py`.

## Añadir otro VPN

Copia la carpeta que más se parezca, cambia en `download.py` las semillas
(endpoints del portal) y en `app.py` la página de logon y las respuestas
particulares del fabricante. El resto (crawler, reescritura de host, servidor
estático, captura) es común.
