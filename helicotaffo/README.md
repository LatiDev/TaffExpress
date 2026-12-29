# HelicoTaffo

Django service that sends spontaneous applications: a reworded mail, and for `MAIN` companies a tailored resume and a watermarked certificate.

## Run

With the whole stack, from the repository root, or alone (with its own database volume) from this folder:

```sh
docker compose up -d --build --wait
```

Copy `.env.example` to `.env` in this folder and fill it in. Run `docker compose up -d --wait` again after a change.

`LAUNCH_MODE=DEV` (default) mails `DEV_EMAIL` instead of the companies and tracks these applications apart from the real ones. `PRO_PASSWORD` is a Gmail app password. Ollama must be running with `OLLAMA_MODEL` pulled.

## Assets

`assets/` is ignored by git: `resume.json`, `photo-resume.jpg`, `mail-main.txt`, `mail-second.txt`, `attachment.pdf` and the company CSV files.

## Commands

Prefix with `docker compose exec helicotaffo python manage.py`:

| Command | Effect |
| --- | --- |
| `createsuperuser` | Account for http://localhost:8000/admin/ |
| `drf_create_token <username>` | API token |
| `import_companies assets/data.csv` | Create or update companies |
| `import_applications assets/applications.csv` | Import the applications sent by the former script |
| `send_applications [--count N] [--session-time SECONDS]` | Send a session, spread over time |

Schedule `send_applications` with cron or the Windows Task Scheduler, using `docker compose exec -T`.

## Coming from the former script

Before the first `PROD` send, import what was already sent, otherwise those companies are contacted again. Import the companies first, then export from the former database with `psql`:

```sql
\copy (SELECT company_id, title, mail, sent_at FROM application) TO 'applications.csv' CSV HEADER
```

Put the file in `assets/` and run `import_applications`.

## API

Send `Authorization: Token <token>`. From n8n workflows, the base URL is `http://helicotaffo:8000`.

| Endpoint | Result |
| --- | --- |
| `GET /health/` | Status, without token |
| `POST /api/token/` | Token from `username` and `password` |
| `/api/companies/` | List, create, update, delete; filter with `?applied=true` or `false` |
| `POST /api/companies/import/` | Import the CSV sent as `file` |
| `POST /api/companies/<number>/apply/` | Send an application to this company |
| `GET /api/applications/` | Sent applications; filter with `?company=<number>` |
| `POST /api/resumes/` | PDF built from `assets/resume.json` |
| `POST /api/resumes/custom/` | PDF built from the JSON body |

## Development

```sh
docker compose run --rm helicotaffo python manage.py test
poetry add <package>
```
