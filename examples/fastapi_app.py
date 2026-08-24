#!/usr/bin/env python3
"""
FastAPI Demo integration for ruledwdl layout rendering.

Requirements:
  pip install fastapi uvicorn ruledwdl

Run:
  PYTHONPATH=src uvicorn examples.fastapi_app:app --reload --port 8000
"""

import sys
from pathlib import Path
from typing import Dict, Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse

# Ensure local module import when running without pip install -e .
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from ruledwdl import render

app = FastAPI(
    title="RuledWDL FastAPI Integration Demo",
    description="Renders WDL component definitions directly to HTML responses in FastAPI.",
    version="0.3.3"
)


# In-memory component definition database mock
MOCK_COMPONENTS_DB: Dict[str, Dict[str, Any]] = {
    "dashboard": {
        "registry": {
            "$version": "2.1",
            "card": {"class": "p-6 bg-slate-900 border border-slate-800 rounded-xl shadow-md mb-4"}
        },
        "components": [
            {
                "layers": "header.hdr > h1.title + p.subtitle < div.grid > div.card*metrics > h3.label + div.val",
                "attr": {
                    ".title": {"text": "FastAPI Analytics Dashboard", "class": "text-2xl font-bold text-white"},
                    ".subtitle": {"text": "Powered by RuledWDL Python core engine", "class": "text-slate-400 mb-6"},
                    ".label": {"text": "${label}", "class": "text-sm text-slate-400 font-medium mb-1"},
                    ".val": {"text": "${value}", "class": "text-3xl font-extrabold text-indigo-400"}
                }
            }
        ],
        "data": {
            "metrics": [
                {"label": "Active Users", "value": "12,450"},
                {"label": "API Requests/sec", "value": "1,820"},
                {"label": "Average Latency", "value": "4.2 ms"}
            ]
        }
    }
}


@app.get("/", response_class=HTMLResponse)
def index():
    payload = MOCK_COMPONENTS_DB["dashboard"]
    body_html = render(payload["registry"], payload["components"], payload["data"])

    page_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>FastAPI + RuledWDL Demo</title>
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-slate-950 text-slate-100 min-h-screen p-8">
  <div class="max-w-4xl mx-auto">
    {body_html}
  </div>
</body>
</html>"""
    return HTMLResponse(content=page_html)


@app.get("/api/render", response_class=HTMLResponse)
def render_custom_component(title: str = "Custom Title", value: str = "100"):
    components = [
        {
            "layers": "div.badge > span.text",
            "attr": {
                ".badge": {"class": "inline-flex items-center px-4 py-2 bg-indigo-900/50 border border-indigo-700 text-indigo-200 rounded-lg font-mono"},
                ".text": {"text": "${title}: ${value}"}
            }
        }
    ]
    html = render({}, components, {"title": title, "value": value})
    return HTMLResponse(content=html)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("examples.fastapi_app:app", host="127.0.0.1", port=8000, reload=True)
