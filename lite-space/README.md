# Python Gradio-Lite deployment
The Python application runs in the browser using Pyodide. It reuses the original Python business logic, validation, response knowledge and conversation context; BrowserModels calls the ONNX versions of two pre-trained Hugging Face models using Transformers.js through Pyodide's Python-to-JavaScript bridge. No Python server or paid Space is required. Model execution uses the WebAssembly runtime, not native PyTorch.

- Topic: Xenova/mobilebert-uncased-mnli
- Sentiment: Xenova/twitter-roberta-base-sentiment-latest

Run `python lite-space/build.py` to rebuild index.html, then upload it to a Static Space. Run `python -m unittest discover -s tests` to test both the normal Python core and the asynchronous adapter with mock inference. The browser runtime must be tested separately.

## Direct Pyodide fallback

The hosted Gradio-Lite runtime encountered a dependency-resolution error for huggingface-hub. The separate fallback uses Pyodide directly, with a thin HTML/JavaScript interface. All validation, routing, response construction and context are executed by Python; the ONNX inference runtime uses Transformers.js through the Python model adapter. Non-Latin script detection works; detection of non-English Latin-script text is best effort and disabled if langdetect is absent.

Build with `python lite-space/build_pyodide.py`. Deploy the generated `pyodide.html` as the Space's `index.html` and keep the Gradio-Lite build as `gradio-lite.html`.

New Python Space: https://huggingface.co/spaces/Murad-Kamran/student-helpdesk-python
