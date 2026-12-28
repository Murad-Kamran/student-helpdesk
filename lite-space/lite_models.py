"""Async model adapters for the browser's Python (Pyodide) runtime."""

RUNTIME_URL = "https://cdn.jsdelivr.net/npm/@huggingface/transformers@3.8.1"
INTENT_MODEL = "Xenova/mobilebert-uncased-mnli"
SENTIMENT_MODEL = "Xenova/twitter-roberta-base-sentiment-latest"


class BrowserModels:
    """Lazy-load the models once; retry loading after a failure."""

    def __init__(self):
        self.runtime = None
        self.pipelines = {}

    async def _pipeline(self, task, model):
        from js import Object
        from pyodide.code import run_js
        from pyodide.ffi import to_js

        if self.runtime is None:
            runtime = await run_js(f"import({RUNTIME_URL!r})")
            runtime.env.allowLocalModels = False
            runtime.env.useBrowserCache = True
            runtime.env.backends.onnx.wasm.numThreads = 1
            self.runtime = runtime
        if task not in self.pipelines:
            options = to_js({"device": "wasm", "dtype": "q8"},
                            dict_converter=Object.fromEntries)
            self.pipelines[task] = await self.runtime.pipeline(task, model, options)
        return self.pipelines[task]

    async def classify(self, text, labels):
        """Pre: validated text, nonempty labels. Post: label and confidence."""
        import js
        from js import Object
        from pyodide.ffi import to_js

        if hasattr(js, "browserModelAdapter"):
            result = await js.browserModelAdapter.classify(text, to_js(list(labels)))
            return str(result.label), float(result.score)
        pipeline = await self._pipeline("zero-shot-classification", INTENT_MODEL)
        options = to_js({"multi_label": False}, dict_converter=Object.fromEntries)
        result = (await pipeline(text, to_js(list(labels)), options)).to_py()
        return str(result["labels"][0]), float(result["scores"][0])

    async def sentiment(self, text):
        """Pre: validated text. Post: sentiment label and confidence."""
        import js
        if hasattr(js, "browserModelAdapter"):
            result = await js.browserModelAdapter.sentiment(text)
            return str(result.label).lower(), float(result.score)
        pipeline = await self._pipeline("text-classification", SENTIMENT_MODEL)
        result = (await pipeline(text)).to_py()[0]
        return str(result["label"]).lower(), float(result["score"])
