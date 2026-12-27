"""Business logic independent of the web interface."""

from collections.abc import Callable
from dataclasses import dataclass
import logging

from faq import FAQ, GREETING, OTHER, HELP, UNCERTAIN, choose_topic, compose_answer, route_message, normalize_message
from conversation import (ConversationContext, KNOWLEDGE, SEMANTIC_LABELS, contextual_reply,
                          domain_answer, fallback_response, follow_up_context)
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
    context: ConversationContext = ConversationContext()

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

    def _conversation_reply(self, clean: str, context: ConversationContext) -> Reply:
        """Pre: validated unsupported/ambiguous text. Post: bounded conversational response."""
        normalized = normalize_message(clean)
        if follow_up_context(clean, context) and normalized in {"when", "how much", "what documents", "which documents", "and when", "how", "and how"}:
            answer, detail = domain_answer(context.topic, clean, context.detail)
            return Reply(answer, context.topic, NOT_ANALYZED, context=ConversationContext(context.topic, detail, "domain"))
        direct = contextual_reply(clean, context)
        if direct is None and len(normalized.split()) >= 3:
            try:
                label, score = validate_prediction(*self.classifier(clean, SEMANTIC_LABELS), SEMANTIC_LABELS)
                if score >= 0.65:
                    direct = contextual_reply(clean, context, label)
            except Exception:
                # The conversational fallback remains usable if optional semantic routing fails.
                pass
        answer, topic = direct or (fallback_response(context), OTHER)
        kind = "domain" if topic in KNOWLEDGE else "outside"
        return Reply(answer, topic, NOT_ANALYZED, context=ConversationContext(context.topic, context.detail, kind))

    def respond(self, text: object, context: ConversationContext | None = None) -> Reply:
        """Pre: untrusted message and per-session context. Post: response and updated context."""
        context = context or ConversationContext()
        try:
            clean = validate_input(text, self.language_detector)
            direct, candidates = route_message(clean)
            if direct is not None:
                answer, topic = direct
                if topic in {OTHER, HELP}:
                    contextual = self._conversation_reply(clean, context)
                    if topic == OTHER or contextual.intent != OTHER:
                        return contextual
                return Reply(answer, topic, NOT_ANALYZED, context=ConversationContext(context.topic, context.detail, "social"))
            (intent, intent_score), (tone, tone_score) = self._predict(clean)
        except InputError as error:
            return Reply(str(error), INVALID_INPUT, NOT_ANALYZED, context=context)
        except Exception as error:
            # Deliberate external-service boundary. Log only error type, never user text.
            logger.warning("Chatbot processing failed (%s)", type(error).__name__)
            return Reply("The AI service is temporarily unavailable. Please try again.", UNAVAILABLE, NOT_ANALYZED, context=context)

        topic, accepted_score = choose_topic(intent, intent_score, candidates)
        if topic == UNCERTAIN:
            return Reply(compose_answer(topic, tone), topic, tone, accepted_score, tone_score, context)
        answer, detail = domain_answer(topic, clean)
        answer = compose_answer(topic, tone, answer)
        return Reply(answer, topic, tone, accepted_score, tone_score, ConversationContext(topic, detail, "domain"))
