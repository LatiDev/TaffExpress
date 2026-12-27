# n8n deployment

n8n 3.7.6 and a FastAPI service, one folder per module:

| Path | Content |
| --- | --- |
| `n8n/` | n8n services, workflows and import script |
| `api/` | FastAPI service |
| `common.yaml` | Settings shared by all services |
| `compose.yaml` | Includes the modules |

## Run

```sh
docker compose up -d --build --wait
```

Open http://localhost:5679, create your account, then create the Gmail and OpenAI credentials and select them in the workflow nodes.

## Settings (`.env`, optional)

| Variable | Purpose |
| --- | --- |
| `BIND_ADDRESS` | `127.0.0.1` for this machine only, `0.0.0.0` for the network |
| `N8N_PORT` | Published n8n port |
| `API_PORT` | Published API port |

## API

FastAPI app in `api/`, served on http://localhost:8000 (docs at `/docs`). From n8n workflows, call it at `http://api:8000`.

Add a dependency, then rebuild:

```sh
poetry -C api add <package>
docker compose up -d --build --wait
```

## Workflows

They are imported **inactive** on the first start only. Stop the old instance before publishing them here, otherwise both instances process the same mailbox.

To import again from scratch, which deletes all data of this instance:

```sh
docker compose down -v
docker compose up -d --wait
```
