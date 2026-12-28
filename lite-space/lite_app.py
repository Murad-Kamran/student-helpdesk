"""Gradio-Lite front end; all response construction is handled by Python."""
import gradio as gr
from inspect import signature
from chatbot import INVALID_INPUT
from conversation import ConversationContext
from lite_logic import LiteChatbot
from lite_models import BrowserModels
from validation import MAX_LENGTH

bot = LiteChatbot(BrowserModels())


def format_prediction(label, score):
    return label.title() if score is None else f"{label.title()} ({score:.0%})"


async def send(message, history, context):
    result = await bot.respond(message, context)
    history = list(history or [])[-18:]
    if result.intent != INVALID_INPUT:
        history.append({"role": "user", "content": message.strip()})
    history.append({"role": "assistant", "content": result.answer})
    return ("", history, format_prediction(result.intent, result.intent_score),
            format_prediction(result.sentiment, result.sentiment_score), result.context)


with gr.Blocks(title="Student Helpdesk AI | Python") as demo:
    context = gr.State(ConversationContext())
    gr.Markdown("# Student Helpdesk AI\nPython chatbot powered by Gradio-Lite. Ask about university services in English.")
    with gr.Row():
        with gr.Column(scale=3):
            chat_options = {"height": 410, "label": "Conversation", "sanitize_html": True}
            if "type" in signature(gr.Chatbot).parameters:
                chat_options["type"] = "messages"
            chat = gr.Chatbot(**chat_options)
            message = gr.Textbox(label=f"Your question (max {MAX_LENGTH} characters)",
                                 placeholder="How do I apply for admission?", lines=2)
            with gr.Row():
                submit = gr.Button("Send", variant="primary")
                clear = gr.Button("Clear")
        with gr.Column(scale=1):
            gr.Markdown("### AI analysis")
            intent = gr.Textbox(label="Detected topic", interactive=False)
            sentiment = gr.Textbox(label="Detected sentiment", interactive=False)
            gr.Markdown("The first university question may take time to download both models. Do not share private student information. Confidence scores are estimates.")
    inputs = [message, chat, context]
    outputs = [message, chat, intent, sentiment, context]
    submit.click(send, inputs, outputs, concurrency_limit=1, concurrency_id="inference")
    message.submit(send, inputs, outputs, concurrency_limit=1, concurrency_id="inference")
    clear.click(lambda: ("", [], "", "", ConversationContext()), outputs=outputs)

demo.launch()
