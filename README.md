# hafele2mqtt

Häfele Connect Mesh → MQTT bridge with Home Assistant discovery.

[![Häfele lights, bridge diagnostics and activity in Home Assistant](docs/img/home-assistant.webp)](docs/img/home-assistant-device.webp)

- Talks Bluetooth Mesh directly to the lights (GATT proxy).
- Uses the keys from your Häfele Connect app export.
- **No Häfele gateway, no cloud account.**

> **White lights only.** Single-colour (dimmable white) Häfele LEDs work: on/off and brightness. Tunable-white (multi-white) and RGB lights currently are **not supported**.

[Quick start](#quick-start) · [Settings](#settings) · [What you get](#what-you-get) · [MQTT commands](#mqtt-commands) · [Security](#security) · [Docs](#docs)

## Quick start

**You need:**

- Linux host with **BlueZ** and a Bluetooth adapter in range of the lights
- An **MQTT broker**
- A **`.connect` export** from the Häfele Connect app (Settings → Share network)
- Docker with Compose

### 1. Get the code

```sh
git clone https://github.com/gatisr/hafele2mqtt.git
cd hafele2mqtt
```

### 2. Add the mesh file and MQTT settings

```sh
mkdir -p config
cp /path/to/Kitchen.connect config/      # any file name is fine
cp .env.example .env
```

Edit `.env`: set `MQTT_HOST`, `MQTT_USER`, `MQTT_PASS`. Everything else is optional, see [Settings](#settings).

### 3. Check, then start

```sh
docker compose run --rm hafele2mqtt python -m app.main --validate   # no Bluetooth or MQTT needed
docker compose up -d --build
```

- `--validate` prints every light, group, scene and topic, then exits.
- Lights then show up in Home Assistant by themselves.
- Something does not work? → [Troubleshooting](docs/troubleshooting.md)

### Alternative: ready-made image

Multi-arch (`linux/amd64`, `linux/arm64`) on GitHub Container Registry. Skip the clone; you still need `config/` and `.env` from step 2.

```yaml
services:
  hafele2mqtt:
    image: ghcr.io/gatisr/hafele2mqtt:latest
    container_name: hafele2mqtt
    restart: unless-stopped
    network_mode: host                 # required for Bluetooth
    env_file: .env
    volumes:
      - /var/run/dbus:/var/run/dbus
      - ./config:/config:ro            # your .connect file
      - ./data:/data                   # must be writable: holds the mesh counter
    tmpfs:
      - /tmp
```

Then `docker compose up -d`.

## Settings

All go in `.env`. Only the first three are required; the rest are shown with their defaults.

```ini
# --- Required ---
MQTT_HOST=mqtt.example.lan
MQTT_USER=changeme
MQTT_PASS=changeme

# --- Most used ---
#MQTT_PORT=1883
#MQTT_TLS=false            # true = encrypt the broker connection (usually with MQTT_PORT=8883)
#BLE_ADAPTER=              # pin one Bluetooth adapter; use its MAC, not hci0. Empty = auto
#POLL_INTERVAL=30          # seconds between state polls; 0 = off
#TTL=5                     # relay hops; raise it if distant lights do not respond
#LOG_LEVEL=INFO            # CRITICAL, ERROR, WARNING, INFO or DEBUG

# --- Less common ---
#PROXY_ADDRESS=            # pin one proxy light by BLE address. Empty = auto
#BASE_TOPIC=hafele         # topic prefix for commands and state
#DISCOVERY_PREFIX=homeassistant   # changing it orphans entities: purge first
#CMD_RATE_LIMIT=10         # incoming commands per second
#CMD_QUEUE_MAX=64          # incoming commands held at once

# --- Leave empty: a wrong value breaks the bridge silently ---
#SRC_ADDR=
#IV_INDEX=
```

- Every setting, with full comments: [.env.example](.env.example)
- Details: [TLS](docs/mqtt.md#mqtt-over-tls) · [adapter choice](docs/bluetooth.md#which-radio-the-bridge-uses) · [purge](docs/home-assistant.md#cleaning-up-orphaned-entities) · [command limits](docs/mqtt.md#limits-on-incoming-commands) · [mesh internals](docs/mesh-internals.md)

### Mesh file

Default: drop one `*.connect` file into `config/`. Nothing to set.

Other ways (first one set wins):

| Variable | Use when |
| --- | --- |
| `MESH_FILE` | `/config` holds several exports and you want to name one |
| `MESH_DIR` | The export lives somewhere other than `/config` |
| `MESH_JSON` | A secret manager injects the file contents as a string |
| `MESH_JSON_BASE64` | Same, base64-encoded (Portainer, Kubernetes secrets) |

### Renaming entities

- Optional: put an `entities.yaml` next to the `.connect` file.
- It can rename entities, pin ids, set icons, hide things.
- `--dump-overrides` writes a complete starting file.
- Details → [Home Assistant docs](docs/home-assistant.md#overriding-names-entitiesyaml)

## What you get

| In Häfele Connect | In Home Assistant |
| --- | --- |
| Light (white) | `light.*` (on/off, brightness) |
| Light (tunable white, RGB) | Not supported |
| Group | `light.*`, so existing groups keep working |
| Scene | `scene.*` |
| (the bridge itself) | Diagnostic sensors: link state, adapter, signal strength, drops |

- **Auto-discovery.** Nothing goes into `configuration.yaml`.
- **State stays correct** after a wall switch or the Häfele app (polling).
- **Stable `unique_id`** across re-export and re-provisioning, so dashboards and automations survive.

## MQTT commands

```sh
mosquitto_pub -t 'hafele/light/hafele_0010/set' -m '{"state":"ON","brightness":128}'
mosquitto_pub -t 'hafele/light/hafele_0010/set' -m '{"state":"OFF"}'
mosquitto_pub -t 'hafele/scene/3/set'           -m 'ON'
```

- Ids of your own lights: run `--validate`.
- Full topic list → [MQTT docs](docs/mqtt.md)

## Security

- **The `.connect` file is a key to your lights.** Keep it out of git (already in `.gitignore`); treat `config/` like a password file.
- **MQTT is plaintext by default.** Fine on a LAN you control; turn on `MQTT_TLS` anywhere else.
- **Anything that can publish to `hafele/…/set` controls the lights.** Use broker ACLs.
- **The container runs as root and mounts the host's D-Bus socket** (BlueZ needs it). Run it on a machine you trust, not a shared box → [design notes](docs/design.md#deliberate-omissions).
- It opens no listening port.
- Reporting a vulnerability → [SECURITY.md](SECURITY.md)

## Docs

| Topic | File |
| --- | --- |
| Something does not work | [Troubleshooting](docs/troubleshooting.md) |
| Topics, TLS, command limits | [MQTT](docs/mqtt.md) |
| Entities, naming, `entities.yaml`, cleanup | [Home Assistant](docs/home-assistant.md) |
| Radio choice and reconnect behaviour | [Bluetooth](docs/bluetooth.md) |
| IV index, sequence numbers, why state is kept on disk | [Mesh internals](docs/mesh-internals.md) |
| Build and deploy with `scripts/deploy.sh` | [Deploying](docs/deploying.md) |
| Code layout, supported platforms, what is left out on purpose | [Design](docs/design.md) |
| Contributing | [CONTRIBUTING.md](CONTRIBUTING.md) |
| Release history | [CHANGELOG.md](CHANGELOG.md) |

## Development

```sh
pip install -r requirements-dev.txt
python -m pytest
```

- Tests need no Bluetooth, broker or hardware.
- `tests/fixtures/sample.connect` is fictional. Never commit a real network export.

## Licence

MIT, see [LICENSE](LICENSE).

Häfele is a trademark of its respective owner. This is an independent, unofficial implementation written against the published Bluetooth Mesh Profile specification. It is not affiliated with, endorsed by or supported by Häfele.
