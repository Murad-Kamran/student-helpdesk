"""Browser-independent unit tests for the asynchronous Python adapter."""
import sys
import unittest
from pathlib import Path
from unittest.mock import AsyncMock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lite-space"))
from lite_logic import LiteChatbot
from chatbot import INVALID_INPUT, UNAVAILABLE, NOT_ANALYZED
from conversation import ConversationContext
from faq import FAQ


class LiteTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.adapter = AsyncMock()
        self.topic = "tuition fees and payments"
        self.adapter.classify.return_value = (self.topic, .85)
        self.adapter.sentiment.return_value = ("negative", .91)
        self.bot = LiteChatbot(self.adapter, lambda _: "en")

    async def test_domain(self):
        reply = await self.bot.respond("I am upset about fees")
        self.assertEqual(reply.intent, self.topic)
        self.assertEqual(reply.sentiment, "negative")
        self.assertEqual(reply.intent_score, .85)
        self.assertIn("sorry", reply.answer.lower())
        self.adapter.classify.assert_awaited_once_with("I am upset about fees", tuple(FAQ))

    async def test_empty(self):
        self.assertEqual((await self.bot.respond(" ")).intent, INVALID_INPUT)
        self.adapter.classify.assert_not_awaited()

    async def test_long(self):
        self.assertEqual((await self.bot.respond("a"*501)).intent, INVALID_INPUT)

    async def test_unsupported_script(self):
        self.assertEqual((await self.bot.respond("مرحبا")).intent, INVALID_INPUT)

    async def test_greeting(self):
        reply = await self.bot.respond("Hello")
        self.assertEqual(reply.sentiment, NOT_ANALYZED)
        self.adapter.classify.assert_not_awaited()

    async def test_adapter_failure(self):
        self.adapter.classify.side_effect = RuntimeError()
        self.assertEqual((await self.bot.respond("fees")).intent, UNAVAILABLE)

    async def test_sentiment_failure(self):
        self.adapter.sentiment.side_effect = RuntimeError()
        self.assertEqual((await self.bot.respond("fees")).intent, UNAVAILABLE)

    async def test_invalid_prediction(self):
        self.adapter.classify.return_value = ("fake", .9)
        self.assertEqual((await self.bot.respond("fees")).intent, UNAVAILABLE)

    async def test_context(self):
        first = await self.bot.respond("fees")
        reply = await self.bot.respond("how much", first.context)
        self.assertEqual(reply.intent, self.topic)
        self.adapter.classify.assert_awaited_once()

    async def test_unrelated(self):
        reply = await self.bot.respond("weather forecast")
        self.assertIn("weather", reply.answer.lower())
        self.adapter.classify.assert_not_awaited()

    async def test_context_isolation(self):
        first = await self.bot.respond("fees")
        new = await self.bot.respond("what do you mean", ConversationContext())
        self.assertNotEqual(first.context.topic, new.context.topic)

    async def test_optional_semantic_failure(self):
        self.adapter.classify.side_effect = RuntimeError()
        result = await self.bot.respond("please tell me something")
        self.assertNotEqual(result.intent, UNAVAILABLE)


if __name__ == "__main__":
    unittest.main()
