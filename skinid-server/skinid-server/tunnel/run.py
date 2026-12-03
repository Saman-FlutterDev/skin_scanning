#!/usr/bin/env python3
"""Runs skinID + a Cloudflare Quick Tunnel and publishes the public URL to a GitHub Gist.

The app reads that Gist before every scan, so a changed tunnel URL needs no app update.

Env vars:
  API_TOKEN     secret the app sends as X-API-Key (strongly recommended - the URL is public)
  GITHUB_TOKEN  classic personal access token with the "gist" scope   } both optional, but without
  GIST_ID       id of a gist containing a file named url.txt         } them you must paste the URL by hand
  GIST_FILE     file name inside the gist (default url.txt)
  PORT          local port (default 8000)
  CF_PROTOCOL   http2 (default; works on networks that block UDP/QUIC) or quic
"""
import json, os, re, shutil, subprocess, sys, threading, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = int(os.getenv("PORT", "8000"))
CF = os.getenv("CLOUDFLARED_BIN") or shutil.which("cloudflared") or ("cloudflared.exe" if os.name == "nt" else "cloudflared")
PROTO = os.getenv("CF_PROTOCOL", "http2")
GH_TOKEN, GIST_ID = os.getenv("GITHUB_TOKEN", ""), os.getenv("GIST_ID", "")
GIST_FILE = os.getenv("GIST_FILE", "url.txt")
GH_API = os.getenv("GITHUB_API", "https://api.github.com")
URL_RE = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")


def log(*a):
    print(time.strftime("[%H:%M:%S]"), *a, flush=True)


def http_ok(url, tries, delay=2):
    for _ in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=8) as r:
                if r.status == 200:
                    return True
        except Exception:
            pass
        time.sleep(delay)
    return False


def publish(url):
    if not (GH_TOKEN and GIST_ID):
        log("GITHUB_TOKEN/GIST_ID not set -> paste this URL into the app manually:", url)
        return
    body = json.dumps({"files": {GIST_FILE: {"content": url}}}).encode()
    req = urllib.request.Request(
        f"{GH_API}/gists/{GIST_ID}", data=body, method="PATCH",
        headers={"Authorization": f"Bearer {GH_TOKEN}", "Accept": "application/vnd.github+json",
                 "User-Agent": "skinid-tunnel", "Content-Type": "application/json"})
    for i in range(4):
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                log("published to gist:", r.status)
                return
        except Exception as e:
            log("gist publish failed:", e)
            time.sleep(3 * (i + 1))
    log("COULD NOT publish; paste this URL into the app manually:", url)


def announce(url):
    # new trycloudflare hostnames need a few seconds before they resolve
    if os.getenv("SKIP_TUNNEL_CHECK") or http_ok(f"{url}/health", tries=30):
        log("=" * 60); log("PUBLIC URL:", url); log("=" * 60)
        publish(url)
    else:
        log("tunnel URL never became reachable:", url)


def start_server():
    return subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "src.app.main:app", "--host", "127.0.0.1", "--port", str(PORT)], cwd=ROOT)


def main():
    if not os.getenv("API_TOKEN"):
        log("WARNING: API_TOKEN is not set - anyone with the URL can use your server.")
    server = start_server()
    if not http_ok(f"http://127.0.0.1:{PORT}/health", tries=90):
        log("server did not start (check the error above)"); server.terminate(); sys.exit(1)
    log("local server up on port", PORT)
    last = None
    try:
        while True:
            if server.poll() is not None:
                log("server died, restarting"); server = start_server(); time.sleep(5)
            tun = subprocess.Popen([CF, "tunnel", "--url", f"http://127.0.0.1:{PORT}", "--protocol", PROTO, "--no-autoupdate"],
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            for line in tun.stdout:
                m = URL_RE.search(line)
                if m and m.group(0) != last and "api.trycloudflare.com" not in m.group(0):
                    last = m.group(0)
                    threading.Thread(target=announce, args=(last,), daemon=True).start()
            log("tunnel stopped, restarting in 5 s (the URL will change)")
            time.sleep(5)
    except KeyboardInterrupt:
        log("stopping")
    finally:
        server.terminate()


if __name__ == "__main__":
    main()
