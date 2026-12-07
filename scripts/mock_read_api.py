import json
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles


ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
SOURCES = json.loads((EXAMPLES / "sources.json").read_text(encoding="utf-8"))
ISSUES = json.loads((EXAMPLES / "issues.json").read_text(encoding="utf-8"))
DETAILS = {
    item["issue"]["fingerprint"]: item
    for item in json.loads((EXAMPLES / "issue_details.json").read_text(encoding="utf-8"))
}

app = FastAPI(title="Mini Sentry · локальный стенд фронтенда")


@app.get("/sources")
def get_sources() -> dict:
    return SOURCES


@app.get("/issues")
def get_issues(source: str | None = None) -> dict:
    if source is None:
        return ISSUES
    return {"items": [issue for issue in ISSUES["items"] if issue["source"] == source]}


@app.get("/issues/{fingerprint}")
def get_details(fingerprint: str) -> dict:
    if fingerprint not in DETAILS:
        raise HTTPException(status_code=404, detail="Issue not found")
    return DETAILS[fingerprint]


# Страница и данные доступны с одного порта, поэтому в fetch используются пути из контракта.
app.mount("/static", StaticFiles(directory=ROOT / "frontend"), name="static")
app.mount("/", StaticFiles(directory=ROOT / "frontend", html=True), name="frontend")

