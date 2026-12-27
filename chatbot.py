"""Business logic independent of the web interface."""

from collections.abc import Callable
from dataclasses import dataclass
import logging

from faq import FAQ, GREETING, compose_answer, is_casual_greeting
from models import classify_intent, analyze_sentiment, detect_language
from validation import InputError, LanguageDetector, Prediction, validate_input, validate_prediction

INVALID_INPUT = "invalid input"
UNAVAILABLE = "unavailable"
NOT_ANALYZED = "not analyzed"
SENTIMENTS = frozenset({"positive", "neutral", "negative"})
Classifier = Callable[[str, tuple[str, ...]], Prediction]
SentimentAnalyzer = Callable[[str], Prediction]
logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Reply:
    answer: str
    intent: str
    sentiment: str
    intent_score: float | None = None
    sentiment_score: float | None = None

    @classmethod
    def error(cls, answer: str, status: str) -> "Reply":
        return cls(answer, status, NOT_ANALYZED)


class StudentChatbot:
    """Invariant: both model adapters and the language detector are callable."""

    def __init__(
        self,
        classifier: Classifier = classify_intent,
        sentiment: SentimentAnalyzer = analyze_sentiment,
        language_detector: LanguageDetector = detect_language,
    ) -> None:
        if not all(callable(adapter) for adapter in (classifier, sentiment, language_detector)):
            raise TypeError("Model adapters must be callable")
        self.classifier = classifier
        self.sentiment = sentiment
        self.language_detector = language_detector

    def _predict(self, text: str) -> tuple[Prediction, Prediction]:
        """Pre: validated input. Post: valid intent and sentiment predictions."""
        intent = validate_prediction(*self.classifier(text, tuple(FAQ)), FAQ)
        sentiment = validate_prediction(*self.sentiment(text), SENTIMENTS)
        return intent, sentiment

    def respond(self, text: object) -> Reply:
        """Pre: untrusted message. Post: structured response or safe error."""
        try:
            clean = validate_input(text, self.language_detector)
            if is_casual_greeting(clean):
                return Reply(FAQ[GREETING], GREETING, NOT_ANALYZED)
            (intent, intent_score), (tone, tone_score) = self._predict(clean)
        except InputError as error:
            return Reply.error(str(error), INVALID_INPUT)
        except Exception as error:
            # Deliberate external-service boundary. Log only error type, never user text.
            logger.warning("Chatbot processing failed (%s)", type(error).__name__)
            return Reply.error("The AI service is temporarily unavailable. Please try again.",
                               UNAVAILABLE)

        answer, topic = compose_answer(intent, intent_score, tone)
        return Reply(answer, topic, tone, intent_score, tone_score)
