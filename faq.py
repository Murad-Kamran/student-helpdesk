"""Reviewed, general-purpose guidance; no invented university-specific rules."""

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


def compose_answer(intent: str, confidence: float, tone: str) -> tuple[str, str]:
    """Pre: validated intent, sentiment and confidence. Post: guidance and topic."""
    if confidence < MIN_CONFIDENCE:
        answer, topic = FALLBACK, UNCERTAIN
    else:
        answer, topic = FAQ[intent], intent

    if tone == "negative":
        answer = "I'm sorry this has been frustrating. " + answer
    elif tone == "positive" and topic != GREETING:
        answer = "Glad to help! " + answer
    return answer, topic
