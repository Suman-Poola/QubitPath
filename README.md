# Ancillia
Learning Platform for students of all ages to deepen/introduce their understanding of Quantum Computing

## Run it

Double-click `run.bat`, or in PowerShell:

```powershell
.\run.ps1            # http://localhost:8501, reachable from this computer only
.\run.ps1 -Lan       # also reachable from other devices on your network (e.g. to test on a phone)
.\run.ps1 -Dev       # show full error details in the browser while you work on the code
```

The first run installs the packages in `requirements.txt`. Tests: `python -m unittest discover tests`.

## Hosting (Render)

Ancillia runs on Render as a Python web service, deployed from this GitHub repo's `main` branch (D30). `render.yaml`
holds the same settings as a Blueprint (New > Blueprint in Render). Settings:

| Setting | Value |
|---|---|
| Build command | `pip install -r requirements.txt` |
| Start command | `streamlit run app.py --server.address 0.0.0.0 --server.port $PORT --server.headless true` |
| Health check path | `/_stcore/health` |
| Memory | 1 GB or more (the app peaks around 300 MB with one visitor) |

Python's version comes from `.python-version`. The live site has no secrets file, so sign-in stays off and everyone
learns as a guest; add one only when accounts are ready (D29).

### Pointing ancillia.org at Render (Cloudflare)

1. In Render, open the service's **Settings > Custom Domains** and add `ancillia.org` and `www.ancillia.org`
   (a Blueprint adds both itself).
2. In Cloudflare **DNS**, add two `CNAME` records with the target `<service>.onrender.com` (shown in Render): name `@`
   for `ancillia.org` (Cloudflare flattens it) and name `www`. Start them as **DNS only** (gray cloud) so Render can
   verify the domain and issue its certificates.
3. Once Render shows both domains as verified, you may switch them to **Proxied** (orange cloud). If you do, set
   **SSL/TLS** to **Full (strict)**; "Flexible" makes an endless redirect loop. Streamlit needs WebSockets, which
   Cloudflare allows by default (**Network > WebSockets**).
4. Check `https://ancillia.org/_stcore/health` returns `ok`, then open the site and run through one lesson.
