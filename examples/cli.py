#!/usr/bin/env python3
"""
Plain Python CLI Demo for ruledwdl layout rendering.
Run: PYTHONPATH=src python3 examples/cli.py
"""

import sys
from pathlib import Path
from ruledwdl import render

# Ensure local package import if running without pip install
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))


def main():
    print("===========================================")
    print("       WDL Python Layout Engine CLI Demo   ")
    print("===========================================\n")

    registry = {
        "$version": "2.1",
        "hdr": {"class": "border-b border-slate-800 py-4 mb-12"},
        "container": {"class": "container mx-auto px-4 flex justify-between items-center"},
        "logo": {"class": "text-xl font-bold text-indigo-400"},
        "hero": {"class": "text-center max-w-2xl mx-auto my-12"},
        "hero-title": {"class": "text-4xl font-extrabold tracking-tight mb-4 text-white"},
        "hero-desc": {"class": "text-lg text-slate-400 mb-6"},
        "btn-primary": {"class": "px-6 py-3 bg-indigo-600 hover:bg-indigo-700 text-white font-medium rounded-lg shadow-lg transition-colors"},
        "card": {"class": "p-6 bg-slate-800/50 border border-slate-700/50 rounded-xl mb-4"}
    }

    components = [
        # Header navigation
        {
            "layers": "header.hdr > div.container > span.logo + nav.navigation",
            "attr": {
                ".logo": {"text": "WDL Python Engine"},
            }
        },
        # Hero Section
        {
            "layers": "section.hero > h1.hero-title + p.hero-desc + a.btn-primary",
            "attr": {
                ".hero-title": {"text": "WDL Python Engine Core"},
                ".hero-desc": {"text": "A zero-dependency, pure Python 3 port of Web Definition Language component rendering engine."},
                ".btn-primary": {"text": "Explore Docs", "href": "#"}
            }
        },
        # Features List
        {
            "layers": "div.features > div.card*features > h3.title + p.desc",
            "attr": {
                ".title": {"text": "${title}", "class": "text-xl font-bold text-indigo-300 mb-2"},
                ".desc": {"text": "${desc}", "class": "text-slate-400"}
            }
        }
    ]

    data = {
        "features": [
            {"title": "Zero Dependencies", "desc": "Runs natively using pure Python standard library."},
            {"title": "FastAPI & Django Ready", "desc": "Embed WDL JSON component definitions cleanly inside API responses."},
            {"title": "1:1 Spec Parity", "desc": "Identical rendering specification as @ruledwdl/csr and ruledwdl-php."}
        ]
    }

    print("Compiling component definitions to HTML...")
    html = render(registry, components, data)

    output_file = Path(__file__).parent / "output.html"
    output_file.write_text(html, encoding="utf-8")

    print(f"Success! HTML compiled cleanly ({len(html)} bytes).")
    print(f"Saved to: {output_file.resolve()}\n")
    print("HTML Output Preview:\n" + "-" * 50)
    print(html[:400] + "...\n" + "-" * 50)


if __name__ == "__main__":
    main()
