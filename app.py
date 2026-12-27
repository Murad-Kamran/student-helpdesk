"""Gradio user interface for the student helpdesk."""

import gradio as gr
from chatbot import StudentChatbot, MAX_LENGTH

bot = StudentChatbot()


def send(message, history):
    result = bot.respond(message)
    # Bound the conversation display; do not echo oversized or invalid input.
    history = list(history or [])[-18:]
    if result.intent != "invalid input":
        history.append({"role": "user", "content": message.strip()})
    history.append({"role": "assistant", "content": result.answer})
    intent = result.intent.title()
    sentiment = result.sentiment.title()
    if result.intent_score is not None:
        intent += f" ({result.intent_score:.0%})"
    if result.sentiment_score is not None:
        sentiment += f" ({result.sentiment_score:.0%})"
    return "", history, intent, sentiment


with gr.Blocks(theme=gr.themes.Soft(primary_hue="indigo", neutral_hue="slate"),
               title="Student Helpdesk AI") as demo:
    gr.Markdown("# Student Helpdesk AI\nAsk about university services in English.")
    with gr.Row():
        with gr.Column(scale=3):
            chat = gr.Chatbot(type="messages", height=410, label="Conversation",
                              sanitize_html=True)
            message = gr.Textbox(placeholder="How do I apply for a scholarship?",
                                 label=f"Your question (max {MAX_LENGTH} characters)",
                                 lines=2, max_lines=4)
            with gr.Row():
                submit = gr.Button("Send", variant="primary")
                clear = gr.Button("Clear")
            gr.Examples(
                examples=["How do I apply for admission?",
                          "I am upset about my tuition fees.",
                          "Where can I check my exam results?",
                          "How can I register for courses?"],
                inputs=message,
            )
        with gr.Column(scale=1):
            gr.Markdown("### AI analysis")
            intent = gr.Textbox(label="Detected topic", interactive=False)
            sentiment = gr.Textbox(label="Detected sentiment", interactive=False)
            gr.Markdown("The topic and sentiment are model estimates. This bot provides "
                        "general guidance, not official university policy. "
                        "Do not share passwords or private student information.")

    for event in (submit.click, message.submit):
        event(send, [message, chat], [message, chat, intent, sentiment],
              concurrency_limit=1, concurrency_id="inference")
    clear.click(lambda: ("", [], "", ""), outputs=[message, chat, intent, sentiment],
                queue=False)

if __name__ == "__main__":
    demo.queue(max_size=16).launch()
