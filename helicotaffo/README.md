# HelicoTaffo

Django service that sends spontaneous applications: a mail built from a template, and for `MAIN` companies a resume and a watermarked certificate.

## Run

With the whole stack, from the repository root, or alone (with its own database volume) from this folder. Ports are published only in development, see [the root README](../README.md); alone, use `docker compose -f compose.yaml -f compose.dev.yaml up -d --build --wait`.

```sh
docker compose up -d --build --wait
```

Copy `.env.example` to `.env` in this folder and fill it in. Run `docker compose up -d --wait` again after a change.

`LAUNCH_MODE=DEV` (default) mails `DEV_EMAIL` instead of the companies and tracks these applications apart from the real ones. `PRO_PASSWORD` is a Gmail app password.

## Assets

`assets/` is ignored by git: `resume.json`, `photo-resume.jpg`, `mail-main.txt`, `mail-second.txt`, and `attachment.pdf`.

## Commands

Prefix with `docker compose exec helicotaffo python manage.py`:

| Command | Effect |
| --- | --- |
| `createsuperuser` | Account for http://localhost:8000/admin/ (development only) |
| `import_applications assets/applications.csv` | Import the applications sent by the former script |
| `send_applications [--count N] [--session-time SECONDS]` | Send a session, spread over time |

Schedule `send_applications` with cron or the Windows Task Scheduler, using `docker compose exec -T`.

## Coming from the former script

Before the first `PROD` send, import what was already sent, otherwise those companies are contacted again. Add the companies first, through the admin or the API, then export from the former database with `psql`:

```sql
\copy (SELECT company_id, title, mail, sent_at FROM application) TO 'applications.csv' CSV HEADER
```

Put the file in `assets/` and run `import_applications`.

## API

No token needed. From n8n workflows, the base URL is `http://helicotaffo:8000`.

| Endpoint | Result |
| --- | --- |
| `GET /health/` | Status |
| `/api/companies/` | List, create, update, delete; filter with `?applied=true` or `false` |
| `POST /api/companies/<number>/apply/` | Send an application to this company |
| `GET /api/companies/<number>/recipient/` | Address to mail, `DEV_EMAIL` in `DEV` mode |
| `GET /api/companies/<number>/certificate/` | Watermarked certificate |
| `POST /api/companies/<number>/record/` | Record an application sent elsewhere, from `title` and `body` |
| `GET /api/applications/` | Sent applications; filter with `?company=<number>` |
| `GET /api/resumes/` | Content of `assets/resume.json` |
| `POST /api/resumes/` | PDF built from `assets/resume.json` |
| `POST /api/resumes/custom/` | PDF built from the JSON body |
| `POST /api/resumes/tailored/` | Default resume with a new `job`, `about`, `qualities` and `skills` order |

## Development

```sh
docker compose run --rm helicotaffo python manage.py test
poetry add <package>
```
