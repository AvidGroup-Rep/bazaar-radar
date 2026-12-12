# Local SearXNG

Run these commands from the repository root in PowerShell. Generate a fresh secret for local use and keep it out of Git.

```powershell
$env:SEARXNG_SECRET = python -c "import secrets; print(secrets.token_hex(32))"
docker compose -f ops/searxng/docker-compose.yml up -d
curl.exe http://127.0.0.1:8888/healthz
bazaar-radar research "Anker 65W charger" --searxng-url http://127.0.0.1:8888
docker compose -f ops/searxng/docker-compose.yml down
```

Wait for the health check to return OK before querying. Use a persistent secret from your environment for repeated deployments. The historical scan exception in .gitleaksignore matches only the removed example placeholder in commit 9f3037b.
