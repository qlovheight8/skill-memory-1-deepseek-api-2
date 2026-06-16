# Final Security Audit

Version: `1.0.0`

## Fixed In Final Hardening

- Business and admin APIs now support `X-API-Key` protection through `APP_API_KEY`.
- Production mode fails closed when API key protection is required but `APP_API_KEY` is missing.
- Health endpoints remain public so deployment monitors can still check liveness and readiness.
- Final acceptance automatically sends `X-API-Key` when `APP_API_KEY` is configured.
- MySQL backup output is ignored through `backups/` so database dumps are not committed.
- `.env` remains ignored and should contain all real credentials.

## Verified

- No pasted Baidu Qianfan token was found in tracked code paths during release checks.
- Python dependencies report no broken requirements with `pip check`.
- Tests cover local no-key development, configured API key rejection/acceptance, and production
  fail-closed behavior.
- Restore script refuses to run unless `-Force` is explicitly provided.

## Operational Requirements

- Rotate any API token that was pasted into chat or shared outside the deployment machine.
- Set a strong `APP_API_KEY` before exposing the service outside local personal use.
- Keep `.env`, `backups/`, `.venv/`, and generated cache folders out of Git.
- Run `scripts/final_acceptance.py` after deployment and before handoff.
- Run `scripts/backup_mysql.ps1` before risky upgrades or data migrations.

## Known Residual Risks

- This MVP does not include user accounts, roles, or audit login history. `APP_API_KEY` is a simple
  shared-key protection layer, suitable for personal/local or controlled small-team use.
- Transport security is not provided by the app itself. Use a reverse proxy with HTTPS if exposed
  beyond localhost.
- External API quota and availability for DeepSeek and Baidu Qianfan remain operational
  dependencies.
