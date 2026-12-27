import KNOWLEDGE from './knowledge.json' with {type:'json'};
export {KNOWLEDGE};
const FOLLOW_UP = new RegExp("^(?:what (?:do )?you mean|what does (?:that|it) mean|what do you mean by that|explain(?: it| that| more)?|clarify|tell me more|i (?:do not|dont) understand|why|how|when|how much|what documents|what about (?:it|that|this)|and (?:when|how|why)|which (?:one|documents|semester)|then what|what next)(?: please)?$");
const COMPLAINT = new RegExp("\\b(?:can not answer|cannot answer|cant answer|not answering|did not answer|didnt answer|not helpful|useless|wrong answer|you are wrong|you do not understand|you dont understand|what you do|what do you do)\\b");
const COMPLAINT_SIGNAL = new RegExp("\\b(?:can not|cannot|cant|not|wrong|useless|didnt|dont)\\b");
export const SEMANTIC_LABELS = Object.freeze(["asking for explanation of the previous response", "asking about the assistant's abilities", "complaining or expressing frustration with the assistant", "asking about an unrelated subject"]);
const SCOPE = "I can explain university processes and help you work out your next step. I cannot access private student records, live university dates or unrelated information.";
const OFF_TOPIC = [
  [
    "\\b(?:weather|temperature|forecast)\\b",
    "I don't have live weather information."
  ],
  [
    "\\b(?:cricket|football|match|sports|world cup)\\b",
    "I don't track live sports scores or match results."
  ],
  [
    "\\b(?:poem|joke|story|song)\\b",
    "Creative writing is outside my student-helpdesk role."
  ],
  [
    "\\b(?:math|equation|calculate|programming|code|coding|python|c\\+\\+)\\b",
    "I focus on university administration rather than solving subject homework."
  ],
  [
    "\\b(?:stock|crypto|bitcoin|investment)\\b",
    "I don't provide market or investment advice."
  ]
];

/** Per-tab context contains a recent topic and detail, not a shared transcript. */
export function initialContext(){return {topic:'',detail:'',lastKind:''};}
export function detailFor(topic,normalized,previous=''){
  const records=KNOWLEDGE[topic]?.details??[];
  return records.find(r=>new RegExp(`\\b(?:${r.pattern})\\b`).test(normalized))??records.find(r=>r.id===previous);
}
export function domainAnswer(topic,normalized,previous=''){
  const d=detailFor(topic,normalized,previous);
  return d?{answer:d.answer,detail:d.id}:{answer:KNOWLEDGE[topic].default,detail:''};
}
export function followUpContext(normalized,context){
  return Boolean(context.topic&&context.lastKind==='domain'&&FOLLOW_UP.test(normalized));
}
export function contextualReply(normalized,context,label=''){
  const complaint=(COMPLAINT.test(normalized)&&COMPLAINT_SIGNAL.test(normalized))||label===SEMANTIC_LABELS[2];
  if(complaint){
    const previous=context.topic?` Were you asking about ${context.topic}?`:'';
    return {answer:"I'm sorry I wasn't helpful. I can guide you through student services, but I don't have access to official records or dates."+previous+" Tell me what information you need, and I'll try to be more specific.",topic:'conversation support'};
  }
  if(label===SEMANTIC_LABELS[1]||/^(?:what (?:do )?you do|what can you do|what are you able to do|what is your job)$/.test(normalized))
    return {answer:"I help with university admissions, fees, exam results, scholarships, course registration and campus services. I can explain processes and ask follow-up questions, but I can't access private student data.",topic:'assistant information'};
  if(FOLLOW_UP.test(normalized)||label===SEMANTIC_LABELS[0]){
    if(context.lastKind==='domain'&&Object.hasOwn(KNOWLEDGE,context.topic)){
      const d=detailFor(context.topic,'',context.detail);
      return {answer:d?.explain??KNOWLEDGE[context.topic].default,topic:context.topic};
    }
    return {answer:SCOPE+' Which university service were you asking about?',topic:'conversation support'};
  }
  for(const [pattern,message] of OFF_TOPIC){
    if(new RegExp(pattern).test(normalized))return {answer:message+' I can still help with university-related questions.'+(context.topic?` Would you like to return to ${context.topic}?`:''),topic:'unrelated or other question'};
  }
  return null;
}
export function fallbackResponse(context){
  return context.topic?`I didn't understand that message. Were you still asking about ${context.topic}, or would you like help with a different university service?`:"I couldn't identify a university question in that message. Could you rephrase it or tell me what you need help with: admissions, fees, exams, scholarships, courses, or campus services?";
}
