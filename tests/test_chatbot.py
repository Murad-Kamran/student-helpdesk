"""Deterministic tests: no model weights or network required."""

import unittest

from chatbot import StudentChatbot
from validation import InputError, PredictionError, MAX_LENGTH, validate_input, validate_prediction
from faq import FAQ, FALLBACK, IDENTITY_REPLY, OUT_OF_SCOPE_REPLY


def model_for(label="admissions and applications", score=0.91):
    return lambda text, labels: (label, score)


def mood_for(label="neutral", score=0.85):
    return lambda text: (label, score)


def bot_for(intent="admissions and applications", tone="neutral", confidence=0.91):
    return StudentChatbot(model_for(intent, confidence), mood_for(tone), lambda _: "en")


def fail(*args):
    raise RuntimeError("private diagnostic")


class ChatbotTests(unittest.TestCase):
    def test_casual_greeting_bypasses_models(self):
        result = StudentChatbot(fail, fail, lambda _: "en").respond("Hello what are u doing")
        self.assertEqual(result.intent, "greetings and thanks")
        self.assertIsNone(result.intent_score)
        self.assertEqual(result.answer, FAQ[result.intent])

    def test_greeting_with_substantive_question(self):
        result = bot_for(intent="tuition fees and payments").respond("Hi, how do I pay fees?")
        self.assertEqual(result.intent, "tuition fees and payments")

    def test_identity_question_variants(self):
        for text in ("What are u", "Who are you?", "What's your name", "what can u do", "Hey what are u"):
            with self.subTest(text=text):
                result = StudentChatbot(fail, fail, lambda _: "en").respond(text)
                self.assertEqual(result.answer, IDENTITY_REPLY)
                self.assertEqual(result.intent, "assistant information")
                self.assertIsNone(result.intent_score)

    def test_unsupported_text_does_not_call_models(self):
        for text in ("What's the weather?", "asdfghjkl", "Who won the cricket results?", "Write me a poem", "2+2 equals what"):
            with self.subTest(text=text):
                result = StudentChatbot(fail, fail, lambda _: "en").respond(text)
                self.assertEqual(result.answer, OUT_OF_SCOPE_REPLY)
                self.assertIsNone(result.intent_score)

    def test_social_closing_and_help(self):
        bot = StudentChatbot(fail, fail, lambda _: "en")
        for text, topic in (("thanks", "greetings and thanks"), ("goodbye", "farewell"), ("help please", "help request")):
            with self.subTest(text=text):
                self.assertEqual(bot.respond(text).intent, topic)

    def test_wrong_model_topic_uses_single_supported_topic(self):
        result = bot_for(intent="examinations and results").respond("How do I pay tuition fees?")
        self.assertEqual(result.intent, "tuition fees and payments")
        self.assertIsNone(result.intent_score)

    def test_low_model_score_single_topic_is_unscored(self):
        result = bot_for(confidence=0.10).respond("Admissions?")
        self.assertEqual(result.intent, "admissions and applications")
        self.assertIsNone(result.intent_score)

    def test_conflicting_multi_topic_prediction_requests_clarification(self):
        result = bot_for(intent="examinations and results").respond("Admissions and tuition fees?")
        self.assertEqual(result.intent, "uncertain")
        self.assertIsNone(result.intent_score)

    def test_empty(self):
        self.assertEqual(bot_for().respond("").intent, "invalid input")

    def test_whitespace(self):
        self.assertEqual(bot_for().respond("   ").intent, "invalid input")

    def test_wrong_type(self):
        self.assertEqual(bot_for().respond(None).intent, "invalid input")

    def test_overlong(self):
        self.assertEqual(bot_for().respond("a" * (MAX_LENGTH + 1)).intent, "invalid input")

    def test_maximum_length(self):
        self.assertEqual(len(validate_input("a" * MAX_LENGTH)), MAX_LENGTH)

    def test_trim(self):
        self.assertEqual(validate_input("  Exams  "), "Exams")

    def test_no_letters(self):
        self.assertEqual(bot_for().respond("123?!").intent, "invalid input")

    def test_non_latin_language(self):
        self.assertEqual(bot_for().respond("مجھے فیس بتائیں").intent, "invalid input")

    def test_non_english_latin_language(self):
        with self.assertRaises(InputError):
            validate_input("Bonjour je veux des informations", lambda _: "fr")

    def test_valid_admissions(self):
        result = bot_for().respond("How do I apply for admission?")
        self.assertEqual(result.intent, "admissions and applications")
        self.assertEqual(result.answer, FAQ[result.intent])

    def test_fee_category(self):
        result = bot_for(intent="tuition fees and payments").respond("Fees?")
        self.assertIn("fee voucher", result.answer)

    def test_all_intents_have_answers(self):
        prompts = ("Admissions?", "Fees?", "Exams?", "Scholarships?", "Courses?", "Campus library?")
        for category, prompt in zip(list(FAQ)[:6], prompts):
            with self.subTest(category=category):
                result = bot_for(intent=category).respond(prompt)
                self.assertEqual(result.answer, FAQ[category])

    def test_negative_sentiment(self):
        result = bot_for(tone="negative").respond("I hate these fees")
        self.assertTrue(result.answer.startswith("I'm sorry"))
        self.assertEqual(result.sentiment, "negative")

    def test_positive_sentiment(self):
        self.assertTrue(bot_for(tone="positive").respond("Great, tell me about fees").answer.startswith("Glad"))

    def test_low_confidence(self):
        result = bot_for(confidence=0.20).respond("Tell me about admissions and fees")
        self.assertEqual(result.answer, FALLBACK)
        self.assertEqual(result.intent, "uncertain")

    def test_model_failure(self):
        bot = StudentChatbot(fail, mood_for(), lambda _: "en")
        result = bot.respond("Fees please")
        self.assertEqual(result.intent, "unavailable")
        self.assertNotIn("private diagnostic", result.answer)

    def test_sentiment_model_failure(self):
        bot = StudentChatbot(model_for(), fail, lambda _: "en")
        self.assertEqual(bot.respond("Fees please").intent, "unavailable")

    def test_bad_intent_label(self):
        self.assertEqual(bot_for(intent="unknown").respond("Fees").intent, "unavailable")

    def test_invalid_score(self):
        self.assertEqual(bot_for(confidence=float("nan")).respond("Fees").intent, "unavailable")

    def test_invalid_sentiment_label(self):
        self.assertEqual(bot_for(tone="unknown").respond("Fees").intent, "unavailable")

    def test_model_skipped_on_invalid_input(self):
        def unexpected(*args):
            self.fail("Model called for empty input")
        bot = StudentChatbot(unexpected, unexpected)
        self.assertEqual(bot.respond("").intent, "invalid input")

    def test_control_character(self):
        self.assertEqual(bot_for().respond("Fees\x00 please").intent, "invalid input")

    def test_boolean_confidence_rejected(self):
        with self.assertRaises(PredictionError):
            validate_prediction("neutral", True, {"neutral"})

    def test_confidence_out_of_range(self):
        with self.assertRaises(PredictionError):
            validate_prediction("neutral", 1.1, {"neutral"})

    def test_unknown_language_can_continue(self):
        self.assertEqual(validate_input("Can you help with fees", lambda _: None),
                         "Can you help with fees")

    def test_language_detector_failure_is_safe(self):
        bot = StudentChatbot(model_for(), mood_for(), fail)
        self.assertEqual(bot.respond("Can you help me please").intent, "unavailable")

    def test_invalid_adapter(self):
        with self.assertRaises(TypeError):
            StudentChatbot(classifier=None)


if __name__ == "__main__":
    unittest.main()
