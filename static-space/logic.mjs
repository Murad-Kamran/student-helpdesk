/** Pure input validation and response construction, independent of the DOM and models. */
export const MAX_LENGTH = 500;
export const MIN_CONFIDENCE = 0.35;
export const INVALID_INPUT = 'invalid input';
export const UNAVAILABLE = 'unavailable';
export const NOT_ANALYZED = 'not analyzed';
export const FAQ = Object.freeze({
  'admissions and applications': "Check your university's official admissions portal for eligibility, deadlines and application instructions. Prepare your academic records and required identification before applying.",
  'tuition fees and payments': "Check the student portal or accounts office for your current fee voucher, payment deadline and approved payment methods. Keep your payment receipt.",
  'examinations and results': "Check the examinations office or student portal for the latest timetable, result announcements and examination instructions. Contact the examinations office about discrepancies.",
  'scholarships and financial aid': "Ask the financial aid office for available scholarships, eligibility criteria, application deadlines and the documents required.",
  'courses and registration': "Review your program's study plan and consult your academic advisor for course registration, prerequisites and elective selection.",
  'campus facilities and student services': "Contact student affairs for information about campus facilities, library access, transport, accommodation and other student services.",
  'greetings and thanks': "Hello! I can help with admissions, fees, exams, scholarships, courses and campus services. What would you like to know?",
  'unrelated or other question': "I specialize in university student services. Please ask about admissions, fees, exams, scholarships, courses or campus services."
});
const GREETING = 'greetings and thanks';
export const TOPICS = Object.freeze(Object.keys(FAQ));
const SENTIMENTS = ['positive','neutral','negative'];
const FALLBACK = 'I am not sure which university service you need. Could you clarify whether your question is about admissions, fees, exams, scholarships, courses or campus services?';

export class InputError extends Error {}

/** Pre: any input. Post: nonempty, trimmed text of at most 500 characters. */
export function validateInput(text) {
  if (typeof text !== 'string') throw new InputError('Please enter a text question.');
  if (text.length > MAX_LENGTH) throw new InputError('Please use at most 500 characters.');
  const cleaned = text.trim();
  if (!cleaned) throw new InputError('Please enter a question.');
  const letters = cleaned.match(/\p{L}/gu) ?? [];
  if (letters.length === 0) throw new InputError('Please include words in your question.');
  if (letters.some(char => !/\p{Script=Latin}/u.test(char))) {
    throw new InputError('Please ask your question in English.');
  }
  if ([...cleaned].some(char => /\p{Cc}/u.test(char) && !/\s/u.test(char))) {
    throw new InputError('Please remove unsupported control characters.');
  }
  return cleaned;
}

/** Post: recognized label and finite confidence in [0, 1]. */
export function validatePrediction(prediction, labels) {
  if (!prediction || !labels.includes(prediction.label) ||
      typeof prediction.score !== 'number' || !Number.isFinite(prediction.score) ||
      prediction.score < 0 || prediction.score > 1) {
    throw new Error('Invalid model output');
  }
  return prediction;
}

function unscoredReply(answer, intent) {
  return { answer, intent, sentiment: NOT_ANALYZED, intentScore: null, sentimentScore: null };
}

export function composeAnswer(intent, confidence, tone) {
  const topic = confidence < MIN_CONFIDENCE ? 'uncertain' : intent;
  let answer = topic === 'uncertain' ? FALLBACK : FAQ[topic];
  if (tone === 'negative') answer = "I'm sorry this has been frustrating. " + answer;
  else if (tone === 'positive' && topic !== 'greetings and thanks') answer = 'Glad to help! ' + answer;
  return { answer, topic };
}

/** Recognize complete social messages, without swallowing substantive questions. */
export function isCasualGreeting(text) {
  const normalized = text.toLowerCase().replace(/[^a-z0-9 ]/g, ' ').trim().replace(/\s+/g, ' ');
  const greeting = '(?:hi|hello|hey|good morning|good afternoon|good evening)';
  const smallTalk = '(?:how are (?:you|u)|what are (?:you|u) doing|what do (?:you|u) do|what can (?:you|u) do|how is it going)';
  const thanks = '(?:thanks|thank you|thank u)';
  return new RegExp(`^(?:${greeting}(?: ${smallTalk})?|${smallTalk}|${thanks})$`).test(normalized);
}

/** Pre: untrusted text and callable adapter. Post: structured answer or safe error. */
export async function respond(text, adapter, onProgress = () => {}) {
  try {
    const clean = validateInput(text);
    if (isCasualGreeting(clean)) return unscoredReply(FAQ[GREETING], GREETING);
    const intent = validatePrediction(await adapter.classify(clean, TOPICS, onProgress), TOPICS);
    const sentiment = validatePrediction(await adapter.sentiment(clean, onProgress), SENTIMENTS);
    const { answer, topic } = composeAnswer(intent.label, intent.score, sentiment.label);
    return { answer, intent: topic, sentiment: sentiment.label,
      intentScore: intent.score, sentimentScore: sentiment.score };
  } catch (error) {
    if (error instanceof InputError) return unscoredReply(error.message, INVALID_INPUT);
    return unscoredReply('The AI models could not complete the request. Check your connection and try again.', UNAVAILABLE);
  }
}
