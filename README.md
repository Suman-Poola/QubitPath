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

Ancillia runs on Render as a Python web service, deployed from this GitHub repo (D30). Settings:

| Setting | Value |
|---|---|
| Build command | `pip install -r requirements.txt` |
| Start command | `streamlit run app.py --server.address 0.0.0.0 --server.port $PORT --server.headless true` |
| Health check path | `/_stcore/health` |
| Memory | 1 GB or more (the app peaks around 300 MB with one visitor) |

Python's version comes from `.python-version`. The live site has no secrets file, so sign-in stays off and everyone
learns as a guest; add one only when accounts are ready (D29).
