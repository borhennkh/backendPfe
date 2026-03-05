Place your Keycloak realm export here as `realm-export.json`.

HOW TO EXPORT:
  1. Open http://<your-keycloak-ip>:8080/admin
  2. Switch to the `kids-app` realm (top-left dropdown)
  3. Go to Realm settings → click the Action button (top-right) → "Partial export"
  4. Enable "Include clients" and "Include groups and roles"
  5. Click Export and save the file as `keycloak/realm-export.json`

This file IS committed to git so every team member gets the same Keycloak config on `docker compose up`.
