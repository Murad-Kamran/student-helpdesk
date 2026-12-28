"""Package the Python modules in one portable Gradio-Lite HTML page."""
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HERE = ROOT / "lite-space"
VERSION = "5.45.0"


def file_tag(name, path, entrypoint=False):
    flag = " entrypoint" if entrypoint else ""
    return f'<gradio-file name="{name}"{flag}>\n{escape(path.read_text(encoding="utf-8"), quote=False)}\n</gradio-file>'


def build():
    tags = [file_tag(name, ROOT / name) for name in
            ("chatbot.py", "faq.py", "validation.py", "models.py", "conversation.py")]
    tags.append(file_tag("knowledge.json", ROOT / "static-space" / "knowledge.json"))
    tags.extend(file_tag(name, HERE / name) for name in ("lite_models.py", "lite_logic.py"))
    tags.append(file_tag("app.py", HERE / "lite_app.py", True))
    html = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Student Helpdesk AI | Python</title>
<script type="module" crossorigin src="https://cdn.jsdelivr.net/npm/@gradio/lite@{VERSION}/dist/lite.js"></script>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@gradio/lite@{VERSION}/dist/lite.css">
</head><body>
<gradio-lite>
<gradio-requirements>langdetect==1.0.9</gradio-requirements>
{chr(10).join(tags)}
</gradio-lite>
</body></html>'''
    (HERE / "index.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    build()
