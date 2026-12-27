"""Deterministic tests: no model weights or network required."""

import unittest

from chatbot import StudentChatbot
from validation import InputError, PredictionError, MAX_LENGTH, validate_input, validate_prediction
from faq import FAQ, FALLBACK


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
        for category in FAQ:
            with self.subTest(category=category):
                result = bot_for(intent=category).respond("Help please")
                self.assertEqual(result.answer, FAQ[category])

    def test_negative_sentiment(self):
        result = bot_for(tone="negative").respond("I hate these fees")
        self.assertTrue(result.answer.startswith("I'm sorry"))
        self.assertEqual(result.sentiment, "negative")

    def test_positive_sentiment(self):
        self.assertTrue(bot_for(tone="positive").respond("Great").answer.startswith("Glad"))

    def test_low_confidence(self):
        result = bot_for(confidence=0.20).respond("A question")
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
        self.assertEqual(bot_for(intent="unknown").respond("Help").intent, "unavailable")

    def test_invalid_score(self):
        self.assertEqual(bot_for(confidence=float("nan")).respond("Help").intent, "unavailable")

    def test_invalid_sentiment_label(self):
        self.assertEqual(bot_for(tone="unknown").respond("Help").intent, "unavailable")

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
