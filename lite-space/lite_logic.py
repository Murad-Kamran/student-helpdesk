"""Adapt asynchronous browser inference to the original tested Python chatbot."""
from chatbot import StudentChatbot, Reply, INVALID_INPUT, UNAVAILABLE, NOT_ANALYZED
from conversation import ConversationContext, SEMANTIC_LABELS, contextual_reply, follow_up_context
from faq import FAQ, HELP, OTHER, normalize_message, route_message
from models import detect_language
from validation import InputError, validate_input

SHORT_FOLLOW_UPS = frozenset({"when", "how much", "what documents", "which documents",
                              "and when", "how", "and how"})


class LiteChatbot:
    """Per-message predictions are passed to the existing synchronous business logic."""

    def __init__(self, adapter, language_detector=detect_language):
        self.adapter = adapter
        self.language_detector = language_detector

    async def respond(self, text, context=None):
        """Pre: untrusted text. Post: a Reply with next context or safe error."""
        context = context or ConversationContext()
        try:
            clean = validate_input(text, self.language_detector)
        except InputError as exc:
            return Reply(str(exc), INVALID_INPUT, NOT_ANALYZED, context=context)
        except Exception:
            return Reply("The AI service is temporarily unavailable. Please try again.",
                         UNAVAILABLE, NOT_ANALYZED, context=context)

        direct, _ = route_message(clean)
        intent = None
        tone = None
        try:
            if direct is None:
                intent = await self.adapter.classify(clean, tuple(FAQ))
                tone = await self.adapter.sentiment(clean)
            elif direct[1] in {OTHER, HELP}:
                normalized = normalize_message(clean)
                short_followup = follow_up_context(clean, context) and normalized in SHORT_FOLLOW_UPS
                if not short_followup and contextual_reply(clean, context) is None and len(normalized.split()) >= 3:
                    try:
                        intent = await self.adapter.classify(clean, SEMANTIC_LABELS)
                    except Exception:
                        pass  # Optional model routing must not break a basic fallback.
        except Exception:
            return Reply("The AI service is temporarily unavailable. Please try again.",
                         UNAVAILABLE, NOT_ANALYZED, context=context)

        def classify(_text, _labels):
            if intent is None:
                raise RuntimeError("No classification output")
            return intent

        def sentiment(_text):
            if tone is None:
                raise RuntimeError("No sentiment output")
            return tone

        bot = StudentChatbot(classify, sentiment, self.language_detector)
        return bot.respond(clean, context)
