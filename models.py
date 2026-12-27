"""Hugging Face inference adapters, initialized only when needed."""

from functools import lru_cache

INTENT_MODEL = "MoritzLaurer/deberta-v3-xsmall-zeroshot-v1.1-all-33"
SENTIMENT_MODEL = "cardiffnlp/twitter-roberta-base-sentiment-latest"


@lru_cache(maxsize=1)
def intent_pipeline():
    from transformers import pipeline

    return pipeline("zero-shot-classification", model=INTENT_MODEL, device=-1, trust_remote_code=False)


@lru_cache(maxsize=1)
def sentiment_pipeline():
    from transformers import pipeline

    return pipeline("sentiment-analysis", model=SENTIMENT_MODEL, device=-1, trust_remote_code=False)


def classify_intent(text: str, categories: tuple[str, ...]) -> tuple[str, float]:
    """Pre: validated input and nonempty labels. Post: predicted label and score."""
    result = intent_pipeline()(text, candidate_labels=list(categories), multi_label=False)
    return result["labels"][0], result["scores"][0]


def analyze_sentiment(text: str) -> tuple[str, float]:
    """Pre: validated input. Post: sentiment label and score."""
    result = sentiment_pipeline()(text, truncation=True)[0]
    return result["label"].lower(), result["score"]


def detect_language(text: str) -> str | None:
    """Best-effort language detector for longer input."""
    from langdetect import DetectorFactory, detect
    from langdetect.lang_detect_exception import LangDetectException

    DetectorFactory.seed = 0
    try:
        return detect(text)
    except LangDetectException:
        return None
