# Run skinID on your PC and make it public with Cloudflare Quick Tunnel (free, no card, no account)

## One-time setup
1. Python 3.10, 3.11 or 3.12 (NOT 3.13: mediapipe 0.10.14 has no wheels for it). Then in this folder:
      pip install -r requirements.txt
2. Install cloudflared:
   - Windows: `winget install Cloudflare.cloudflared`  (or download cloudflared-windows-amd64.exe from
     github.com/cloudflare/cloudflared/releases and rename it cloudflared.exe)
   - Mac: `brew install cloudflared`    Linux: download the binary from the same releases page.
3. Make the "address book" (free GitHub account):
   a) gist.github.com -> file name `url.txt`, content `https://placeholder.trycloudflare.com` -> Create SECRET gist.
   b) Copy the gist id (the long code at the end of its address).
   c) The app's raw link is: https://gist.githubusercontent.com/YOUR_GITHUB_NAME/GIST_ID/raw/url.txt
      (put it in lib/api_keys.dart as skinIdUrlFile)
   d) GitHub -> Settings -> Developer settings -> Personal access tokens -> Tokens (classic) ->
      Generate new token, tick ONLY the `gist` scope. Copy it.

## Every time you want the app live
Windows (PowerShell):
   $env:API_TOKEN="your-long-random-secret"; $env:GITHUB_TOKEN="ghp_..."; $env:GIST_ID="abc123..."; python tunnel/run.py
Mac/Linux:
   API_TOKEN=... GITHUB_TOKEN=... GIST_ID=... python3 tunnel/run.py
Wait for "PUBLIC URL: https://....trycloudflare.com" and "published to gist: 200".
Test in a browser: that URL + /health  ->  {"ok":true}

## Honest limits
- Live only while this PC is on, awake, online and the script is running.
- Cloudflare calls Quick Tunnels a testing tool: no uptime guarantee, ~200 simultaneous requests max.
- The URL changes on each restart; the gist fixes that for the app (it may lag by up to ~5 min after a restart).
- A scan takes ~1-3 s on a normal PC. One PC = fine for a few users, not for thousands.
- If cloudflared fails to connect, try CF_PROTOCOL=quic or check your network/ISP.
