# Tiny Matcher (No-Docker Dev)

## Quickstart
```bash
python -m venv .venv
# Windows PowerShell:
. .\.venv\Scripts\Activate.ps1

pip install --upgrade pip
pip install -r requirements.txt

# run api
uvicorn app:app --reload --host 0.0.0.0 --port 8000
