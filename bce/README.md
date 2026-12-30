# BCE

Read-only REST API over the companies of `helicotaffo/assets/data.csv`.

## Run

With the whole stack, from the repository root, or alone (with its own database volume) from this folder. Ports are published only in development, see [the root README](../README.md); alone, use `docker compose -f compose.yaml -f compose.dev.yaml up -d --build --wait`.

```sh
docker compose up -d --build --wait
docker compose exec bce python manage.py import_companies source/data.csv
```

The import replaces all companies, so run it again after the file changes. Rows sharing a company number become one company with several emails.

`helicotaffo/assets/` is mounted read-only as `source/`.

## API

No token needed. The base URL is `http://bce:8000` from n8n workflows, and http://localhost:8001 in development.

| Endpoint | Result |
| --- | --- |
| `GET /api/companies/` | Companies, 50 per page (`?page=2`) |
| `GET /api/companies/<number>/` | One company |
| `GET /health/` | Status |

The list accepts these parameters, which can be combined:

| Parameter | Effect |
| --- | --- |
| `search` | Text in the number, name, city, activity or an email |
| `classification` | `MAIN` or `SECO` |
| `size`, `size__gte`, `size__lte` | Size category |
| `city__iexact` | City, ignoring case |
| `activity__icontains` | Text in the activity |
| `ordering` | `number`, `name`, `city` or `size`, prefixed by `-` to reverse |

## Development

```sh
docker compose run --rm bce python manage.py test
poetry add <package>
```
