"""Reviewed, general-purpose guidance; no invented university-specific rules."""

import re

FAQ = {
    "admissions and applications": "Check your university's official admissions portal for eligibility, deadlines and application instructions. Prepare your academic records and required identification before applying.",
    "tuition fees and payments": "Check the student portal or accounts office for your current fee voucher, payment deadline and approved payment methods. Keep your payment receipt.",
    "examinations and results": "Check the examinations office or student portal for the latest timetable, result announcements and examination instructions. Contact the examinations office about discrepancies.",
    "scholarships and financial aid": "Ask the financial aid office for available scholarships, eligibility criteria, application deadlines and the documents required.",
    "courses and registration": "Review your program's study plan and consult your academic advisor for course registration, prerequisites and elective selection.",
    "campus facilities and student services": "Contact student affairs for information about campus facilities, library access, transport, accommodation and other student services.",
    "greetings and thanks": "Hello! I can help with admissions, fees, exams, scholarships, courses and campus services. What would you like to know?",
    "unrelated or other question": "I specialize in university student services. Please ask about admissions, fees, exams, scholarships, courses or campus services.",
}
FALLBACK = "I am not sure which university service you need. Could you clarify whether your question is about admissions, fees, exams, scholarships, courses or campus services?"

MIN_CONFIDENCE = 0.35
GREETING = "greetings and thanks"
UNCERTAIN = "uncertain"


# Whole-message social rules never override a substantive university question.
IDENTITY = "assistant information"
HELP = "help request"
FAREWELL = "farewell"
OTHER = "unrelated or other question"
IDENTITY_REPLY = "I'm Student Helpdesk AI, a virtual university support assistant. I can explain admissions, fees, exams, scholarships, course registration and campus services. I'm not a human or a general-purpose AI assistant."
HELP_REPLY = "Of course! Tell me what you need help with: admission, fees, exams, scholarships, course registration or campus services."
FAREWELL_REPLY = "Goodbye! Feel free to return whenever you need help with university services."
OUT_OF_SCOPE_REPLY = "I can help with university services, but I may not understand unrelated or unclear messages. Try asking about admissions, tuition fees, exams, scholarships, course registration or campus facilities."
TOPIC_HINTS = {
    "admissions and applications": r"admissions?|university application|application form|applicants?|eligibility|entry test|entrance test|merit|enrol(?:l)?ment|enrol(?:l)?|join (?:the |this |your )?university",
    "tuition fees and payments": r"fees?|tuition|voucher|student payments?|payment deadline|accounts office|fee challan|installments?|instalments?",
    "examinations and results": r"exams?|examinations?|results?|grades?|marks?|timetable|transcript|gpa|cgpa|midterms?|final exams?|rechecking|resit",
    "scholarships and financial aid": r"scholarships?|financial aid|financial assistance|bursar(?:y|ies)|fee waiver|grants?|funding",
    "courses and registration": r"courses?|subjects?|registration|register|prerequisites?|electives?|study plan|credit hours?|semester|class schedule|add drop",
    "campus facilities and student services": r"campus|library|libraries|hostels?|accommodation|student affairs|student services|transport|shuttle|cafeteria|student id|counsel(?:l)?ing",
}
SOCIAL_PATTERNS = (
    (IDENTITY, "I was developed as a software construction lab project using pre-trained Hugging Face models and modular student-helpdesk logic.", r"who (?:made|created|built|developed) you"),
    (IDENTITY, "I identify university topics with a pre-trained AI classifier, analyze sentiment, and use reviewed FAQ guidance to respond. I also recognize common greetings and reject unsupported questions.", r"how do you work|how were you made|how are you made"),
    (IDENTITY, IDENTITY_REPLY, r"(?:what|who) (?:are|is) you|what is your (?:name|purpose|role)|what do you do|what can you (?:do|help(?: me)? with)|how (?:do you work|can you help(?: me)?)|are you (?:a (?:bot|robot|chatbot|human)|real|an ai|ai)|who (?:made|created|built|developed) you|tell me about yourself|introduce yourself|what are your capabilities"),
    (GREETING, FAQ[GREETING], r"(?:hi|hello|hey|good morning|good afternoon|good evening|assalam o alaikum|salam)|how are you(?: doing)?|what are you doing|how is it going|what is up|nice to meet you"),
    (GREETING, "You're welcome! Let me know if you have another university question.", r"(?:thanks|thank you|thanks a lot|thank you very much|thx|ty|much appreciated|ok|okay|alright|got it)"),
    (FAREWELL, FAREWELL_REPLY, r"(?:bye|goodbye|see you|take care|good night|bye bye)"),
    (HELP, HELP_REPLY, r"(?:help(?: me)?|can you help(?: me)?|i need help|help(?: me)? please|please help(?: me)?|i have a question|i am confused|i do not understand|i do not know|tell me more)"),
)
OFF_TOPIC_CONTEXT = r"\b(?:weather forecast|stock market|football results?|cricket results?|match results?|lottery results?|election results?|apply sunscreen|payment for groceries|movie reviews?|recipe for|solve (?:this |a )?(?:math|equation)|write (?:me )?(?:a )?(?:poem|joke|story))\b"
SOCIAL_PREFIX = r"^(?:hi|hello|hey|good morning|good afternoon|good evening|salam) +"


def normalize_message(text: str) -> str:
    """Normalize punctuation and common chat abbreviations for routing only."""
    text = text.lower().replace("’", "'")
    text = re.sub(r"\bwhat's\b", "what is", text)
    text = re.sub(r"\bwho's\b", "who is", text)
    text = re.sub(r"\bhow's\b", "how is", text)
    text = re.sub(r"\bdon't\b", "do not", text)
    text = re.sub(r"\bi'm\b", "i am", text)
    text = " ".join(re.sub(r"[^a-z0-9 ]", " ", text).split())
    abbreviations = {"u": "you", "r": "are", "ur": "your", "wht": "what", "whats": "what is", "plz": "please", "pls": "please"}
    return " ".join(abbreviations.get(word, word) for word in text.split())


def social_reply(normalized: str) -> tuple[str, str] | None:
    """Return a direct response to a complete social or assistant question."""
    without_prefix = re.sub(SOCIAL_PREFIX, "", normalized)
    for topic, answer, pattern in SOCIAL_PATTERNS:
        if re.fullmatch(pattern, normalized) or re.fullmatch(pattern, without_prefix):
            return answer, topic
    return None


def supported_topics(normalized: str) -> tuple[str, ...]:
    """Return only topics supported by explicit words or phrases in the request."""
    return tuple(topic for topic, pattern in TOPIC_HINTS.items()
                 if re.search(rf"\b(?:{pattern})\b", normalized))


def route_message(text: str) -> tuple[tuple[str, str] | None, tuple[str, ...]]:
    """Recognize direct replies, reject unsupported text, or identify eligible topics."""
    normalized = normalize_message(text)
    direct = social_reply(normalized)
    if direct is not None:
        return direct, ()
    if re.search(OFF_TOPIC_CONTEXT, normalized):
        return (OUT_OF_SCOPE_REPLY, OTHER), ()
    candidates = supported_topics(normalized)
    if not candidates:
        return (OUT_OF_SCOPE_REPLY, OTHER), ()
    return None, candidates


def choose_topic(intent: str, score: float, candidates: tuple[str, ...]) -> tuple[str, float | None]:
    """Accept a supported model prediction or use an unscored single-topic match."""
    if intent in candidates and score >= MIN_CONFIDENCE:
        return intent, score
    if len(candidates) == 1:
        return candidates[0], None
    return UNCERTAIN, None


def compose_answer(topic: str, tone: str, guidance: str | None = None) -> str:
    """Pre: resolved topic and validated sentiment. Post: appropriate guidance."""
    answer = FALLBACK if topic == UNCERTAIN else (guidance or FAQ[topic])

    if tone == "negative":
        answer = "I'm sorry this has been frustrating. " + answer
    elif tone == "positive" and topic != GREETING:
        answer = "Glad to help! " + answer
    return answer
