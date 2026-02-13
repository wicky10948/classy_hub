# Classy App — Minimal Flask scaffold

Quick steps to get started on Windows (PowerShell):

1. Create a virtual environment and activate it:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

3. Run the app:

```powershell
python run.py
```

Then open http://127.0.0.1:5000 in your browser.

Notes:
- You can also use `set FLASK_APP=run.py` and `flask run` if preferred.
- The app package is in the `app` folder.
