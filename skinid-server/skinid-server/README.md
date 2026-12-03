# skinID API
POST `/analyze` (multipart field `image`) -> scores 0-100 (higher = healthier) + overlays.
POST `/scan` -> raw skinID output. GET `/health`.
Optional env var `API_TOKEN`; the app sends it as header `X-API-Key`.
Cosmetic estimates only, not medical advice.
