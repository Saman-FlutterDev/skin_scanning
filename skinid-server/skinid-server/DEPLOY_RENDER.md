1. Push this folder to a new GitHub repo (contents at the repo root, Dockerfile visible on the first page).
2. render.com -> sign up with GitHub -> New + -> Web Service -> pick the repo.
3. Language/Runtime: Docker. Instance type: Free. Add env var API_TOKEN = your own random string.
4. Deploy (~5-10 min). Open https://YOUR-NAME.onrender.com/health -> {"ok":true}
