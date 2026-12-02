# VAULT — Digital Banking

A full-stack educational banking simulator, built around a FastAPI API and PostgreSQL. VAULT is an original fictional brand, not a bank, and does not process real money or connect to payment networks.

## Features

- Registration, Argon2 password hashing, JWT authentication (30-minute access tokens).
- Create, list, rename and close your own GEL accounts (zero balance required to close).
- Add virtual demo funds (up to GEL 10,000 per request).
- Transfer between two active accounts belonging to the same user; Decimal amounts, ordered PostgreSQL row locks, atomic balance updates and transaction history.
- Owner-scoped history with pagination, and a responsive banking dashboard using same-origin HTML, CSS and JavaScript.
- Alembic migrations, Docker Compose, pytest integration tests and GitHub Actions configuration.

## Run locally (Windows + Docker Desktop)

Clone the repository or extract the ZIP into a writable folder. Open the project root in VS Code and start Docker Desktop. The following PowerShell commands create a private credentials file outside the repository (only if it does not exist), then start PostgreSQL, apply Alembic migrations and start FastAPI.

```powershell
$envFile = Join-Path $env:LOCALAPPDATA 'vault-banking.env'
if (-not (Test-Path $envFile)) {
    $db = [guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')
    $jwt = [guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')
    @("POSTGRES_PASSWORD=$db", "JWT_SECRET=$jwt", "VAULT_PORT=8085") |
        Set-Content -LiteralPath $envFile -Encoding ascii
}
$env:VAULT_PORT = '8085'
docker compose -p vault-digital-banking --env-file $envFile up -d --build --wait
```

Open <http://localhost:8085> (dashboard) or <http://localhost:8085/docs> (Swagger). The application is bound to localhost. If port 8085 is unavailable, set `VAULT_PORT` to another free port and use that port in your browser. Keep the credentials file private and preserve it when reusing the existing database volume. For an unrelated installation, use a distinct Compose project name and credentials file. Do not delete existing database volumes to troubleshoot startup errors.

Check status or stop the services (without deleting stored data):

```powershell
docker compose -p vault-digital-banking --env-file $envFile ps
docker compose -p vault-digital-banking --env-file $envFile logs backend
docker compose -p vault-digital-banking --env-file $envFile down
```

Try it: create a profile using a made-up email and a unique demo password of at least 15 characters; create two accounts, fund the first with 500 GEL and the second with 200 GEL, transfer 100 GEL, and check that balances are 400/300 GEL and history contains the three records.

## Testing

With the services running, execute:

```powershell
$envFile = Join-Path $env:LOCALAPPDATA 'vault-banking.env'
docker compose -p vault-digital-banking --env-file $envFile exec backend python -m pytest -v
```

Tests run against the separate `vault_test_db`, created automatically when a fresh PostgreSQL volume is initialized. If it is missing, create it with `docker compose -p vault-digital-banking --env-file $envFile exec db createdb -U vault_user vault_test_db`. Test sessions use savepoints and roll back after each test. Never run them against a real database.

Development smoke test (not a substitute for PostgreSQL): set `DATABASE_URL=sqlite://`, `VAULT_SQLITE_SMOKE=1` and an ephemeral `JWT_SECRET` of 32+ characters in your shell, then run `python -m pytest -q`. SQLite cannot verify PostgreSQL row locks or production migrations. The Docker/GitHub Actions configuration targets PostgreSQL.

## Main API

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/signup` | Create profile |
| POST | `/login` | Obtain JWT (form username = email) |
| GET | `/me` | Current user |
| GET / POST | `/accounts` | List / open accounts |
| GET / PATCH / DELETE | `/accounts/{id}` | Read / rename / close |
| POST | `/accounts/{id}/demo-topup` | Add explicitly virtual funds |
| POST | `/transfers` | Transfer within owned accounts |
| GET | `/transfers?limit=20&offset=0` | Paginated activity |
| GET | `/health` | App liveness |

```text
Browser (same-origin)
    -> FastAPI routers / Pydantic validation
    -> JWT user dependency / SQLAlchemy session
    -> Transfer service (lock, validate, mutate, record, commit)
    -> PostgreSQL (Alembic-managed schema)
```

## Implementation notes

The transfer record and balance updates commit together. Accounts are locked in ascending ID order; closing accounts and demo funding also take row locks to avoid racing with transfers. The transfer record has positive-amount and type constraints and an owner/history index. Account balances use `Numeric(18,2)` and a nonnegative constraint. The browser sums decimal strings using integer cents. No JWT is saved in localStorage; refresh requires signing in again. No separate frontend build or CORS setup is needed.

This is a portfolio MVP, not a production banking system or audited ledger. It does not implement real payments, inter-user transfers, double-entry accounting, idempotency keys, fraud controls, comprehensive rate limiting, account recovery, MFA, regulatory compliance, or production monitoring. Use test credentials only. Do not expose it publicly without reviewing public-demo abuse protections, HTTPS, secrets, and hosting limits. The history represents activity after the migration; it does not reconstruct historical transactions.

## Attribution and verification

The original backend was developed by the project author with AI-assisted mentorship. AI assistance was used for the final backend implementation, integration tests, frontend and documentation.

Verification status (December 2, 2026): the author reported 16 passing pytest tests in the Docker environment and successful manual checks of the web interface. These checks are not exhaustive; concurrent PostgreSQL locking behavior, a dedicated security audit, physical-device browser compatibility, GitHub Actions execution and public deployment are not independently verified. The included CI workflow targets PostgreSQL. No live deployment is claimed.
