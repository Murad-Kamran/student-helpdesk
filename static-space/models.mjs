/** Lazy browser adapters for public ONNX Hugging Face models. */
const LIBRARY = 'https://cdn.jsdelivr.net/npm/@huggingface/transformers@3.8.1';
export const INTENT_MODEL = 'Xenova/mobilebert-uncased-mnli';
export const SENTIMENT_MODEL = 'Xenova/twitter-roberta-base-sentiment-latest';
let runtime;
const pipelines = new Map();

async function getRuntime() {
  if (!runtime) {
    runtime = import(LIBRARY).then(module => {
      module.env.allowLocalModels = false;
      module.env.useBrowserCache = true;
      // One thread avoids SharedArrayBuffer/cross-origin isolation requirements.
      module.env.backends.onnx.wasm.numThreads = 1;
      return module;
    }).catch(error => { runtime = undefined; throw error; });
  }
  return runtime;
}

async function getPipeline(task, model, onProgress) {
  if (!pipelines.has(task)) {
    const promise = getRuntime().then(({pipeline}) => pipeline(task, model, {
      device: 'wasm', dtype: 'q8',
      progress_callback: event => {
        if (event.status === 'progress' && Number.isFinite(event.progress)) {
          onProgress(`Downloading ${task === 'zero-shot-classification' ? 'topic' : 'sentiment'} model: ${Math.round(event.progress)}%`);
        }
      }
    })).catch(error => { pipelines.delete(task); throw error; });
    pipelines.set(task, promise);
  }
  return pipelines.get(task);
}

export const adapter = {
  async classify(text, labels, onProgress) {
    onProgress('Loading topic classification model…');
    const classify = await getPipeline('zero-shot-classification', INTENT_MODEL, onProgress);
    onProgress('Identifying question topic…');
    const result = await classify(text, labels, {multi_label: false});
    return { label: result.labels[0], score: result.scores[0] };
  },
  async sentiment(text, onProgress) {
    onProgress('Loading sentiment analysis model…');
    const classify = await getPipeline('text-classification', SENTIMENT_MODEL, onProgress);
    onProgress('Analyzing sentiment…');
    const [result] = await classify(text);
    return { label: result.label.toLowerCase(), score: result.score };
  }
};
