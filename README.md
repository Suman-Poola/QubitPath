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
