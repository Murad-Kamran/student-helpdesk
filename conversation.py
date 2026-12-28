"""Per-session conversational context and grounded subtopic response selection."""
from dataclasses import dataclass
import json
from pathlib import Path
import re

from faq import normalize_message

KNOWLEDGE_PATH = Path(__file__).parent / "static-space" / "knowledge.json"
if not KNOWLEDGE_PATH.is_file():
    KNOWLEDGE_PATH = Path(__file__).parent / "knowledge.json"
KNOWLEDGE = json.loads(KNOWLEDGE_PATH.read_text(encoding="utf-8"))
FOLLOW_UP = re.compile(r"^(?:what (?:do )?you mean|what does (?:that|it) mean|what do you mean by that|explain(?: it| that| more)?|clarify|tell me more|i (?:do not|dont) understand|why|how|when|how much|what documents|what about (?:it|that|this)|and (?:when|how|why)|which (?:one|documents|semester)|then what|what next)(?: please)?$")
COMPLAINT = re.compile(r"\b(?:can not answer|cannot answer|cant answer|not answering|did not answer|didnt answer|not helpful|useless|wrong answer|you are wrong|you do not understand|you dont understand|what you do|what do you do)\b")
COMPLAINT_SIGNAL = re.compile(r"\b(?:can not|cannot|cant|not|wrong|useless|didnt|dont)\b")
SEMANTIC_LABELS = (
    "asking for explanation of the previous response",
    "asking about the assistant's abilities",
    "complaining or expressing frustration with the assistant",
    "asking about an unrelated subject",
)
SCOPE = "I can explain university processes and help you work out your next step. I cannot access private student records, live university dates or unrelated information."
OFF_TOPIC = (
    (r"\b(?:weather|temperature|forecast)\b", "I don't have live weather information."),
    (r"\b(?:cricket|football|match|sports|world cup)\b", "I don't track live sports scores or match results."),
    (r"\b(?:poem|joke|story|song)\b", "Creative writing is outside my student-helpdesk role."),
    (r"\b(?:math|equation|calculate|programming|code|coding|python|c\+\+)\b", "I focus on university administration rather than solving subject homework."),
    (r"\b(?:stock|crypto|bitcoin|investment)\b", "I don't provide market or investment advice."),
)


@dataclass(frozen=True)
class ConversationContext:
    """Only the most recent relevant topic and reply type, never a shared transcript."""
    topic: str = ""
    detail: str = ""
    last_kind: str = ""


def detail_for(topic: str, text: str, previous: str = "") -> dict | None:
    """Pre: a supported topic. Post: the best ordered matching reviewed answer."""
    normalized = normalize_message(text)
    records = KNOWLEDGE.get(topic, {}).get("details", [])
    for record in records:
        if re.search(rf"\b(?:{record['pattern']})\b", normalized):
            return record
    return next((r for r in records if r["id"] == previous), None)


def domain_answer(topic: str, text: str, previous: str = "") -> tuple[str, str]:
    """Return specific grounded guidance and the detail identifier."""
    detail = detail_for(topic, text, previous)
    return (detail["answer"], detail["id"]) if detail else (KNOWLEDGE[topic]["default"], "")


def follow_up_context(text: str, context: ConversationContext) -> bool:
    return bool(context.topic and context.last_kind == "domain" and FOLLOW_UP.fullmatch(normalize_message(text)))


def contextual_reply(text: str, context: ConversationContext, semantic_label: str = "") -> tuple[str, str] | None:
    """Respond to conversational clarification, complaints and unsupported topics."""
    normalized = normalize_message(text)
    label = semantic_label
    complaint = (COMPLAINT.search(normalized) and COMPLAINT_SIGNAL.search(normalized)) or label == SEMANTIC_LABELS[2]
    if complaint:
        previous = f" Were you asking about {context.topic}?" if context.topic else ""
        return ("I'm sorry I wasn't helpful. I can guide you through student services, but I don't have access to official records or dates." + previous + " Tell me what information you need, and I'll try to be more specific.", "conversation support")
    if label == SEMANTIC_LABELS[1] or re.fullmatch(r"what (?:do )?you do|what can you do|what are you able to do|what is your job", normalized):
        return ("I help with university admissions, fees, exam results, scholarships, course registration and campus services. I can explain processes and ask follow-up questions, but I can't access private student data.", "assistant information")
    if FOLLOW_UP.fullmatch(normalized) or label == SEMANTIC_LABELS[0]:
        if context.last_kind == "domain" and context.topic in KNOWLEDGE:
            d = detail_for(context.topic, "", context.detail)
            return (d["explain"] if d else KNOWLEDGE[context.topic]["default"], context.topic)
        return (SCOPE + " Which university service were you asking about?", "conversation support")
    for pattern, message in OFF_TOPIC:
        if re.search(pattern, normalized):
            return (message + " I can still help with university-related questions." + (f" Would you like to return to {context.topic}?" if context.topic else ""), "unrelated or other question")
    return None


def fallback_response(context: ConversationContext) -> str:
    if context.topic:
        return f"I didn't understand that message. Were you still asking about {context.topic}, or would you like help with a different university service?"
    return "I couldn't identify a university question in that message. Could you rephrase it or tell me what you need help with: admissions, fees, exams, scholarships, courses, or campus services?"
