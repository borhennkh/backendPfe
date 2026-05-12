# Kids App — Backend

## First-time setup (every team member)

```bash
# 1. Clone the repo
git clone <repo-url>
cd backend

# 2. Create your .env  (one line to change)
cp .env.example .env
# Open .env and set MACHINE_IP to your local network IP
#   Windows → ipconfig        (look for IPv4 Address under Wi-Fi)
#   macOS   → ipconfig getifaddr en0
#   Linux   → hostname -I | awk '{print $1}'

# 3. Start everything
docker compose up -d
```

That's it. Docker starts:
- **Postgres** on port 5433
- **Keycloak** on port 8080 (realm auto-imported, admin: admin/admin)
- **Backend API** on port 3000

## Mobile app config

Set the base URL in both Flutter apps to:
```
http://<your MACHINE_IP>:3000
```

Set the Keycloak URL to:
```
http://<your MACHINE_IP>:8080
```

## Stop / restart

```bash
docker compose down        # stop
docker compose up -d       # start again
docker compose up -d --build core-service  # after backend code changes
```
