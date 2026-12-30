# n8n deployment

n8n 3.7.6, and the HelicoTaffo and BCE Django services with their PostgreSQL databases, one folder per module:

| Path | Content |
| --- | --- |
| `n8n/` | n8n services, workflows and import script |
| `helicotaffo/` | Application sender, see [its README](helicotaffo/README.md) |
| `bce/` | Company REST API, see [its README](bce/README.md) |
| `common.yaml` | Settings shared by all services |
| `compose.yaml` | Includes the modules, for production |
| `compose.dev.yaml` | Same, with the API and database ports published |

## Run

Production, where only the containers of the stack reach the APIs and databases:

```sh
docker compose up -d --build --wait
```

Development, which also publishes their ports on the host:

```sh
docker compose -f compose.dev.yaml up -d --build --wait
```

Open http://localhost:5679, create your account, then create the Gmail and OpenAI credentials and select them in the workflow nodes.

`EmailReceptionProcessing` also needs a Data Table named `replied_threads` with the text columns `threadId`, `messageId` and `response`. Its rows are not part of the workflow import.

## Settings (`.env`, optional)

| Variable | Purpose |
| --- | --- |
| `BIND_ADDRESS` | `127.0.0.1` for this machine only, `0.0.0.0` for the network |
| `N8N_PORT` | Published n8n port |
| `HELICOTAFFO_PORT` | HelicoTaffo port, development only |
| `BCE_PORT` | BCE port, development only |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | HelicoTaffo database name and credentials, set on the first start only |
| `POSTGRES_PORT` | HelicoTaffo database port on this machine only, development only |
| `BCE_DB`, `BCE_POSTGRES_USER`, `BCE_POSTGRES_PASSWORD` | BCE database name and credentials, set on the first start only |
| `BCE_POSTGRES_PORT` | BCE database port on this machine only, development only |

## Workflows

They are imported **inactive** on the first start only. Stop the old instance before publishing them here, otherwise both instances process the same mailbox.

To import again from scratch, which deletes all data of this instance:

```sh
docker compose down -v
docker compose up -d --wait
```
