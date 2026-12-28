"""Produce a standalone Python-in-browser fallback when Gradio-Lite cannot start."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent.parent
HERE = ROOT / "lite-space"


def model_bridge():
    source = (ROOT / "static-space/models.mjs").read_text(encoding="utf-8")
    return source.replace("export const ", "const ") + """
window.browserModelAdapter = {
  async classify(text, labels) {
    try { return await adapter.classify(text, labels, () => {}); }
    catch (error) { console.warn("Topic model failed:", error); throw error; }
  },
  async sentiment(text) {
    try { return await adapter.sentiment(text, () => {}); }
    catch (error) { console.warn("Sentiment model failed:", error); throw error; }
  }
};
"""


def build():
    sources = {name: (ROOT / name).read_text(encoding="utf-8") for name in
               ("chatbot.py", "validation.py", "faq.py", "conversation.py", "models.py")}
    sources["knowledge.json"] = (ROOT / "static-space/knowledge.json").read_text(encoding="utf-8")
    for name in ("lite_logic.py", "lite_models.py"):
        sources[name] = (HERE / name).read_text(encoding="utf-8")
    files = json.dumps(sources, ensure_ascii=False).replace("<", "\\u003c")
    page = (HERE / "pyodide_template.html").read_text(encoding="utf-8")
    (HERE / "pyodide.html").write_text(page.replace("/* PYTHON_MODULES */", files).replace("/* MODEL_BRIDGE */", model_bridge()), encoding="utf-8")


if __name__ == "__main__":
    build()
