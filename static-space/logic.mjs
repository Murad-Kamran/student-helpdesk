import { KNOWLEDGE, initialContext, domainAnswer, contextualReply, followUpContext, fallbackResponse, SEMANTIC_LABELS } from './conversation.mjs';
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

function unscoredReply(answer, intent, context=initialContext()) {
  return { answer, intent, sentiment: NOT_ANALYZED, intentScore: null, sentimentScore: null, context };
}

// Route complete social messages before model inference, and only trust
// university-topic predictions supported by the wording of the question.
const SOCIAL_PATTERNS = Object.freeze([
  [
    "assistant information",
    "I was developed as a software construction lab project using pre-trained Hugging Face models and modular student-helpdesk logic.",
    "who (?:made|created|built|developed) you"
  ],
  [
    "assistant information",
    "I identify university topics with a pre-trained AI classifier, analyze sentiment, and use reviewed FAQ guidance to respond. I also recognize common greetings and reject unsupported questions.",
    "how do you work|how were you made|how are you made"
  ],
  [
    "assistant information",
    "I'm Student Helpdesk AI, a virtual university support assistant. I can explain admissions, fees, exams, scholarships, course registration and campus services. I'm not a human or a general-purpose AI assistant.",
    "(?:what|who) (?:are|is) you|what is your (?:name|purpose|role)|what do you do|what can you (?:do|help(?: me)? with)|how (?:do you work|can you help(?: me)?)|are you (?:a (?:bot|robot|chatbot|human)|real|an ai|ai)|who (?:made|created|built|developed) you|tell me about yourself|introduce yourself|what are your capabilities"
  ],
  [
    "greetings and thanks",
    "Hello! I can help with admissions, fees, exams, scholarships, courses and campus services. What would you like to know?",
    "(?:hi|hello|hey|good morning|good afternoon|good evening|assalam o alaikum|salam)|how are you(?: doing)?|what are you doing|how is it going|what is up|nice to meet you"
  ],
  [
    "greetings and thanks",
    "You're welcome! Let me know if you have another university question.",
    "(?:thanks|thank you|thanks a lot|thank you very much|thx|ty|much appreciated|ok|okay|alright|got it)"
  ],
  [
    "farewell",
    "Goodbye! Feel free to return whenever you need help with university services.",
    "(?:bye|goodbye|see you|take care|good night|bye bye)"
  ],
  [
    "help request",
    "Of course! Tell me what you need help with: admission, fees, exams, scholarships, course registration or campus services.",
    "(?:help(?: me)?|can you help(?: me)?|i need help|help(?: me)? please|please help(?: me)?|i have a question|i am confused|i do not understand|i do not know|tell me more)"
  ]
]);
const TOPIC_HINTS = Object.freeze({
  "admissions and applications": "admissions?|university application|application form|applicants?|eligibility|entry test|entrance test|merit|enrol(?:l)?ment|enrol(?:l)?|join (?:the |this |your )?university",
  "tuition fees and payments": "fees?|tuition|voucher|student payments?|payment deadline|accounts office|fee challan|installments?|instalments?",
  "examinations and results": "exams?|examinations?|results?|grades?|marks?|timetable|transcript|gpa|cgpa|midterms?|final exams?|rechecking|resit",
  "scholarships and financial aid": "scholarships?|financial aid|financial assistance|bursar(?:y|ies)|fee waiver|grants?|funding",
  "courses and registration": "courses?|subjects?|registration|register|prerequisites?|electives?|study plan|credit hours?|semester|class schedule|add drop",
  "campus facilities and student services": "campus|library|libraries|hostels?|accommodation|student affairs|student services|transport|shuttle|cafeteria|student id|counsel(?:l)?ing"
});
const OFF_TOPIC_CONTEXT = new RegExp("\\b(?:weather forecast|stock market|football results?|cricket results?|match results?|lottery results?|election results?|apply sunscreen|payment for groceries|movie reviews?|recipe for|solve (?:this |a )?(?:math|equation)|write (?:me )?(?:a )?(?:poem|joke|story))\\b");
const SOCIAL_PREFIX = new RegExp("^(?:hi|hello|hey|good morning|good afternoon|good evening|salam) +");
const OTHER = "unrelated or other question";
const OUT_OF_SCOPE_REPLY = "I can help with university services, but I may not understand unrelated or unclear messages. Try asking about admissions, tuition fees, exams, scholarships, course registration or campus facilities.";
const UNCERTAIN = 'uncertain';

export function normalizeMessage(text) {
  const aliases = {u:'you',r:'are',ur:'your',wht:'what',whats:'what is',plz:'please',pls:'please'};
  return text.toLowerCase().replace(/’/g, "'")
    .replace(/\bwhat's\b/g,'what is').replace(/\bwho's\b/g,'who is')
    .replace(/\bhow's\b/g,'how is').replace(/\bdon't\b/g,'do not')
    .replace(/\bi'm\b/g,'i am').replace(/[^a-z0-9 ]/g,' ').trim()
    .split(/\s+/).map(word => Object.hasOwn(aliases,word) ? aliases[word] : word).join(' ');
}

function socialReply(normalized) {
  const withoutPrefix = normalized.replace(SOCIAL_PREFIX,'');
  for (const [topic,answer,pattern] of SOCIAL_PATTERNS) {
    const regex = new RegExp(`^(?:${pattern})$`);
    if (regex.test(normalized) || regex.test(withoutPrefix)) return {answer,topic};
  }
  return null;
}

function supportedTopics(normalized) {
  return Object.entries(TOPIC_HINTS).filter(([,pattern]) =>
    new RegExp(`\\b(?:${pattern})\\b`).test(normalized)
  ).map(([topic]) => topic);
}

export function routeMessage(text) {
  const normalized = normalizeMessage(text);
  const direct = socialReply(normalized);
  if (direct) return {direct,candidates:[]};
  const candidates = OFF_TOPIC_CONTEXT.test(normalized) ? [] : supportedTopics(normalized);
  if (!candidates.length) return {direct:{answer:OUT_OF_SCOPE_REPLY,topic:OTHER},candidates:[]};
  return {direct:null,candidates};
}

export function chooseTopic(intent, score, candidates) {
  if (candidates.includes(intent) && score >= MIN_CONFIDENCE) return {topic:intent,score};
  if (candidates.length === 1) return {topic:candidates[0],score:null};
  return {topic:UNCERTAIN,score:null};
}

export function composeAnswer(topic, tone, guidance=null) {
  let answer = topic === UNCERTAIN ? FALLBACK : (guidance ?? FAQ[topic]);
  if (tone === 'negative') answer = "I'm sorry this has been frustrating. " + answer;
  else if (tone === 'positive' && topic !== GREETING) answer = 'Glad to help! ' + answer;
  return answer;
}


async function conversationReply(clean,adapter,onProgress,context) {
  const normalized=normalizeMessage(clean);
  if(followUpContext(normalized,context)&&['when','how much','what documents','which documents','and when','how','and how'].includes(normalized)){
    const d=domainAnswer(context.topic,normalized,context.detail);
    return unscoredReply(d.answer,context.topic,{topic:context.topic,detail:d.detail,lastKind:'domain'});
  }
  let direct=contextualReply(normalized,context);
  if(!direct&&normalized.split(' ').length>=3){
    try{
      const prediction=validatePrediction(await adapter.classify(clean,SEMANTIC_LABELS,onProgress),SEMANTIC_LABELS);
      if(prediction.score>=.65)direct=contextualReply(normalized,context,prediction.label);
    }catch{ /* Optional semantic routing has a safe fallback. */ }
  }
  const reply=direct??{answer:fallbackResponse(context),topic:OTHER};
  return unscoredReply(reply.answer,reply.topic,{...context,lastKind:Object.hasOwn(KNOWLEDGE,reply.topic)?'domain':'outside'});
}

/** Pre: untrusted text, callable adapter and session context. Post: structured answer and next context or safe error. */
export async function respond(text, adapter, onProgress=()=>{}, context=initialContext()) {
  try{
    const clean=validateInput(text);
    const {direct,candidates}=routeMessage(clean);
    if(direct){
      if([OTHER,'help request'].includes(direct.topic)){
        const routed=await conversationReply(clean,adapter,onProgress,context);
        if(direct.topic===OTHER||routed.intent!==OTHER)return routed;
      }
      return unscoredReply(direct.answer,direct.topic,{...context,lastKind:'social'});
    }
    const intent=validatePrediction(await adapter.classify(clean,TOPICS,onProgress),TOPICS);
    const sentiment=validatePrediction(await adapter.sentiment(clean,onProgress),SENTIMENTS);
    const resolved=chooseTopic(intent.label,intent.score,candidates);
    const d=resolved.topic===UNCERTAIN?null:domainAnswer(resolved.topic,normalizeMessage(clean));
    return {answer:composeAnswer(resolved.topic,sentiment.label,d?.answer),intent:resolved.topic,
      sentiment:sentiment.label,intentScore:resolved.score,sentimentScore:sentiment.score,
      context:d?{topic:resolved.topic,detail:d.detail,lastKind:'domain'}:context};
  }catch(error){
    if(error instanceof InputError)return unscoredReply(error.message,INVALID_INPUT,context);
    return unscoredReply('The AI models could not complete the request. Check your connection and try again.',UNAVAILABLE,context);
  }
}
