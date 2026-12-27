---
title: Student Helpdesk AI
emoji: 🎓
colorFrom: indigo
colorTo: blue
sdk: static
app_file: index.html
pinned: false
---

# Student Helpdesk AI — browser deployment

This free Static Space is the online variant of the [Python/Gradio SCD project](https://github.com/Murad-Kamran/student-helpdesk). The account's Space creation page required a paid plan for standard Gradio/Docker deployment, so this version uses browser-side Transformers.js. It preserves the two AI techniques and a separate, tested business-logic module. It does not use the Python backend to answer live messages.

- Intent: [MobileBERT NLI (ONNX)](https://huggingface.co/Xenova/mobilebert-uncased-mnli)
- Sentiment: [Cardiff NLP RoBERTa (ONNX)](https://huggingface.co/Xenova/twitter-roberta-base-sentiment-latest)

Model weights download on first use; no API key or server-side inference is required. Input is processed in the browser. English language and generic university guidance only. This is not an official university service.

Run the browser-logic tests with `node --test logic.test.mjs`. The tests use deterministic substitutes, not live model outputs. The Python implementation and its PyTest workflow remain in the main GitHub repository.

Reference: [Transformers.js v3.8.1 installation](https://huggingface.co/docs/transformers.js/v3.8.1/en/installation).
