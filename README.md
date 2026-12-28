---
title: Student Helpdesk AI
emoji: 🎓
colorFrom: indigo
colorTo: blue
sdk: gradio
sdk_version: 5.49.1
python_version: "3.11"
app_file: app.py
pinned: false
---

# Student Helpdesk AI

An English-language university helpdesk chatbot for the SCD Open-Ended Lab.
It provides general guidance, not official university policies or individualized records.

## Objective

Apply modular construction, defensive programming, unit testing, Git and CI to an interactive AI application.

## AI techniques

- Zero-shot classification selects an intent from the support categories using [DeBERTa v3 xsmall](https://huggingface.co/MoritzLaurer/deberta-v3-xsmall-zeroshot-v1.1-all-33).
- Sentiment analysis estimates positive, neutral or negative tone using [Cardiff NLP RoBERTa](https://huggingface.co/cardiffnlp/twitter-roberta-base-sentiment-latest).
- Responses are selected from reviewed question-specific guidance, with a tone-sensitive introduction. Per-session context supports clarification and follow-up questions; optional semantic classification and topic-specific redirects handle unsupported requests. This is a focused helpdesk, not a general-purpose generative LLM.

## Architecture

`app.py` (Gradio UI) → `chatbot.py` (AI orchestration) → `validation.py` (input and prediction checks), `models.py` (model adapters), and `faq.py` (knowledge base and response construction).

## Run locally

Use Python 3.11:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

The first question loads the public models from Hugging Face, so internet access is required. Open the local address printed in the terminal.

## Testing

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Tests substitute AI model outputs to test the business logic deterministically without downloading model weights. A separate manual end-to-end check on the deployed app remains necessary.

## Online demo (free Static Space)

[Open the deployed chatbot](https://huggingface.co/spaces/Murad-Kamran/student-helpdesk) or [direct app](https://murad-kamran-student-helpdesk.static.hf.space/index.html).

Standard Gradio Spaces required a paid plan for this account. The free deployed variant is in `static-space/`, using browser-side Transformers.js and MobileBERT plus RoBERTa ONNX models. The original Python/Gradio implementation and its 44 PyTest-compatible tests remain intact. The browser variant has 45 separate Node tests. Models download on first inference; predictions can be incorrect.

## Python browser app

[Python Space](https://huggingface.co/spaces/Murad-Kamran/student-helpdesk-python) contains the Python/Pyodide browser implementation. See [lite-space](lite-space/README.md) for the Python adapters, 12 additional unit tests, and the Gradio-Lite dependency limitation. The original Python backend and prior JavaScript Space remain available.

## Deployment of original Python prototype

Create an empty GitHub repository and an empty Gradio Space in your own accounts. Add their Git URLs as remotes and push the commits. Do not put any tokens in source code.

```bash
git remote add origin https://github.com/YOUR_USERNAME/student-helpdesk.git
git push -u origin main
git remote add space https://huggingface.co/spaces/YOUR_HF_USERNAME/student-helpdesk
git push space main
```

If the Space already has a starter commit, reconcile its history before pushing; do not overwrite unrelated work. If asked for a password, use the platform's supported secure authentication or a scoped token through a credential prompt, not a command URL. The README metadata and requirements configure the Gradio Space.

## Limitations

- English only; language detection is best effort (especially for short phrases and romanized text).
- Classifier and sentiment scores are estimates, not guarantees.
- No private student data or exact institutional policy is stored.
- Models can take time to load on CPU. The app returns a retry message on failure.
- Per-session context supports limited follow-ups; this is not an unrestricted generative chatbot.

## References

- [Hugging Face Spaces configuration](https://huggingface.co/docs/hub/spaces-config-reference)
- [Gradio Spaces documentation](https://huggingface.co/docs/hub/spaces-sdks-gradio)
- [DeBERTa zero-shot model](https://huggingface.co/MoritzLaurer/deberta-v3-xsmall-zeroshot-v1.1-all-33)
- [RoBERTa sentiment model](https://huggingface.co/cardiffnlp/twitter-roberta-base-sentiment-latest)
- [PyTest](https://docs.pytest.org/)
