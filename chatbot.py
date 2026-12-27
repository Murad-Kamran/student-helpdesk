"""Business logic independent of the web interface."""

from dataclasses import dataclass
import logging
import math
import unicodedata

from faq import FAQ, FALLBACK
from models import classify_intent, analyze_sentiment, detect_language

MAX_LENGTH = 500
MIN_CONFIDENCE = 0.35
SENTIMENTS = {"positive", "neutral", "negative"}
logger = logging.getLogger(__name__)


class InputError(ValueError):
    """User-facing validation error."""


@dataclass(frozen=True)
class Reply:
    answer: str
    intent: str
    sentiment: str
    intent_score: float | None = None
    sentiment_score: float | None = None


def validate_input(text, language_detector=detect_language):
    """Pre: untrusted input. Post: trimmed English text, 1–500 characters.
    Raises InputError for invalid input; English detection is best effort.
    """
    if not isinstance(text, str):
        raise InputError("Please enter a text question.")
    if len(text) > MAX_LENGTH:
        raise InputError(f"Please use at most {MAX_LENGTH} characters.")
    cleaned = text.strip()
    if not cleaned:
        raise InputError("Please enter a question.")
    if not any(c.isalpha() for c in cleaned):
        raise InputError("Please include words in your question.")
    if any(c.isalpha() and "LATIN" not in unicodedata.name(c, "") for c in cleaned):
        raise InputError("Please ask your question in English.")
    if len(cleaned.split()) >= 5:
        try:
            language = language_detector(cleaned)
        except Exception:
            # Short or irregular text may not be identifiable; use script check.
            language = None
        if language and language != "en":
            raise InputError("Please ask your question in English.")
    return cleaned


def validate_prediction(label, score, allowed_labels):
    """Post: accepted label and finite score in the interval [0, 1]."""
    if label not in allowed_labels or not isinstance(score, (int, float)):
        raise ValueError("Unexpected model output")
    if not math.isfinite(score) or not 0 <= score <= 1:
        raise ValueError("Invalid confidence score")
    return label, float(score)


class StudentChatbot:
    """Invariant: both model adapters are callable; FAQ labels remain fixed."""

    def __init__(self, classifier=classify_intent, sentiment=analyze_sentiment,
                 language_detector=detect_language):
        if not all(callable(f) for f in (classifier, sentiment, language_detector)):
            raise TypeError("Model adapters must be callable")
        self.classifier = classifier
        self.sentiment = sentiment
        self.language_detector = language_detector

    def respond(self, text):
        """Pre: untrusted message. Post: structured response or safe error.
        Model failures never disclose stack traces or internal details to users.
        """
        try:
            clean = validate_input(text, self.language_detector)
        except InputError as error:
            return Reply(str(error), "invalid input", "not analyzed")
        try:
            intent, intent_score = validate_prediction(
                *self.classifier(clean, tuple(FAQ)), FAQ
            )
            tone, tone_score = validate_prediction(*self.sentiment(clean), SENTIMENTS)
        except Exception:
            logger.warning("Chatbot inference failed", exc_info=False)
            return Reply("The AI service is temporarily unavailable. Please try again.",
                         "unavailable", "not analyzed")

        if intent_score < MIN_CONFIDENCE:
            answer, intent = FALLBACK, "uncertain"
        else:
            answer = FAQ[intent]
        if tone == "negative":
            answer = "I'm sorry this has been frustrating. " + answer
        elif tone == "positive" and intent != "greetings and thanks":
            answer = "Glad to help! " + answer
        return Reply(answer, intent, tone, intent_score, tone_score)
