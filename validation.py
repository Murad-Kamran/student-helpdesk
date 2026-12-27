"""Defensive input and model-output validation."""

from collections.abc import Callable, Collection
import math
import unicodedata

from models import detect_language

MAX_LENGTH = 500
MIN_LANGUAGE_WORDS = 5
ENGLISH_ONLY = "Please ask your question in English."
LanguageDetector = Callable[[str], str | None]
Prediction = tuple[str, float]


class InputError(ValueError):
    """A safe, actionable input validation message."""


class PredictionError(ValueError):
    """The model did not return a valid prediction."""


def _validate_language(text: str, detector: LanguageDetector) -> None:
    """Reject non-Latin scripts and confidently detected non-English input."""
    if any(char.isalpha() and "LATIN" not in unicodedata.name(char, "")
           for char in text):
        raise InputError(ENGLISH_ONLY)
    if len(text.split()) >= MIN_LANGUAGE_WORDS:
        language = detector(text)
        if language is not None and language != "en":
            raise InputError(ENGLISH_ONLY)


def validate_input(
    text: object, language_detector: LanguageDetector = detect_language,
) -> str:
    """Pre: untrusted input. Post: trimmed text of 1–500 characters.
    English detection is best effort; invalid input raises InputError.
    """
    if not isinstance(text, str):
        raise InputError("Please enter a text question.")
    if len(text) > MAX_LENGTH:
        raise InputError(f"Please use at most {MAX_LENGTH} characters.")

    cleaned = text.strip()
    if not cleaned:
        raise InputError("Please enter a question.")
    if not any(char.isalpha() for char in cleaned):
        raise InputError("Please include words in your question.")
    if any(unicodedata.category(char) == "Cc" and not char.isspace()
           for char in cleaned):
        raise InputError("Please remove unsupported control characters.")
    _validate_language(cleaned, language_detector)
    return cleaned


def validate_prediction(
    label: object, score: object, allowed_labels: Collection[str],
) -> Prediction:
    """Post: valid label and finite numeric score between 0 and 1."""
    if not isinstance(label, str) or label not in allowed_labels:
        raise PredictionError("Unexpected model label")
    if isinstance(score, bool) or not isinstance(score, (int, float)):
        raise PredictionError("Unexpected confidence score")
    if not math.isfinite(score) or not 0 <= score <= 1:
        raise PredictionError("Confidence must be between 0 and 1")
    return label, float(score)
