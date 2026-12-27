import test from 'node:test';
import { initialContext, SEMANTIC_LABELS } from './conversation.mjs';
import assert from 'node:assert/strict';
import { validateInput, validatePrediction, respond, FAQ, INVALID_INPUT, UNAVAILABLE } from './logic.mjs';
const fake = (label='admissions and applications', mood='neutral', score=.9) => ({
  classify: async () => ({label,score}),
  sentiment: async () => ({label:mood,score:.85})
});
test('trim English input',()=>assert.equal(validateInput('  Exams? '),'Exams?'));
test('reject empty',()=>assert.throws(()=>validateInput('')));
test('reject whitespace',()=>assert.throws(()=>validateInput('  ')));
test('reject non-text',()=>assert.throws(()=>validateInput(null)));
test('reject excessive length',()=>assert.throws(()=>validateInput('a'.repeat(501))));
test('accept maximum length',()=>assert.equal(validateInput('a'.repeat(500)).length,500));
test('reject no letters',()=>assert.throws(()=>validateInput('123!')));
test('reject Urdu script',()=>assert.throws(()=>validateInput('فیس')));
test('reject control character',()=>assert.throws(()=>validateInput('fees\x00')));
test('reject NaN score',()=>assert.throws(()=>validatePrediction({label:'neutral',score:NaN},['neutral'])));
test('reject unsupported label',()=>assert.throws(()=>validatePrediction({label:'other',score:.9},['neutral'])));
test('reject boolean score',()=>assert.throws(()=>validatePrediction({label:'neutral',score:true},['neutral'])));
test('admissions response',async()=>assert.match((await respond('Admissions?',fake())).answer,/choose a program/));
test('negative empathy',async()=>assert.match((await respond('Fees?',fake('tuition fees and payments','negative'))).answer,/I'm sorry/));
test('positive tone',async()=>assert.match((await respond('Fees?',fake('tuition fees and payments','positive'))).answer,/Glad to help/));
test('low confidence fallback',async()=>assert.equal((await respond('Admissions and fees',fake(undefined,'neutral',.1))).intent,'uncertain'));
test('safe adapter error',async()=>assert.equal((await respond('Fees',{classify:async()=>{throw Error('internal');}})).intent,UNAVAILABLE));
test('invalid input skips model',async()=>assert.equal((await respond('',{classify:()=>assert.fail('called')})).intent,INVALID_INPUT));

test('casual greeting bypasses classifier',async()=>{
  const result=await respond('Hello what are u doing',{classify:()=>assert.fail('classified greeting')});
  assert.equal(result.intent,'greetings and thanks');
  assert.equal(result.intentScore,null);
  assert.equal(result.answer,FAQ['greetings and thanks']);
});
test('greeting plus substantive question uses models',async()=>{
  const result=await respond('Hi, how do I pay fees?',fake('tuition fees and payments'));
  assert.equal(result.intent,'tuition fees and payments');
});

const never = {classify:()=>assert.fail('model should not be called'),sentiment:()=>assert.fail('model should not be called')};
for(const prompt of ['What are u','Who are you?',"What's your name",'what can u do','Hey what are u']) {
  test('assistant identity: '+prompt,async()=>{
    const result=await respond(prompt,never);
    assert.equal(result.intent,'assistant information');
    assert.match(result.answer,/virtual university support assistant/);
    assert.equal(result.intentScore,null);
  });
}
for(const prompt of ["What's the weather?",'asdfghjkl','Who won the cricket results?','Write me a poem','2+2 equals what']) {
  test('safe fallback: '+prompt,async()=>{
    const result=await respond(prompt,never);
    assert.equal(result.intent,'unrelated or other question');
    assert.equal(result.intentScore,null);
  });
}
for(const [prompt,topic] of [['thanks','greetings and thanks'],['goodbye','farewell'],['help please','help request']]) {
  test('social routing: '+prompt,async()=>assert.equal((await respond(prompt,never)).intent,topic));
}
test('wrong model topic does not override explicit fee wording',async()=>{
  const result=await respond('How do I pay tuition fees?',fake('examinations and results'));
  assert.equal(result.intent,'tuition fees and payments');
  assert.equal(result.intentScore,null);
});
test('single supported topic can be used safely after low confidence',async()=>{
  const result=await respond('Admissions?',fake(undefined,'neutral',.1));
  assert.equal(result.intent,'admissions and applications');
  assert.equal(result.intentScore,null);
});
test('conflicting multi-topic query asks for clarification',async()=>{
  const result=await respond('Admissions and tuition fees?',fake('examinations and results'));
  assert.equal(result.intent,'uncertain');
  assert.equal(result.intentScore,null);
});

test('exam release date and contextual explanation',async()=>{
  const first=await respond('When exam result came out',fake('examinations and results'));
  assert.match(first.answer,/won't guess/);
  const next=await respond('What u mean',never,undefined,first.context);
  assert.match(next.answer,/exam session/);
});
test('complaint acknowledges previous topic',async()=>{
  const first=await respond('timetable',fake('examinations and results'));
  const next=await respond('what u do u cant answer a question',never,undefined,first.context);
  assert.match(next.answer,/wasn't helpful.*examinations/);
});
test('off-topic sports answer is specific',async()=>assert.match((await respond('Who won the cricket match?',never)).answer,/sports scores/));
test('gibberish then explanation',async()=>{
  const first=await respond('asdbhaBDHA',never);
  assert.match(first.answer,/rephrase/);
  assert.match((await respond('What u mean',never,undefined,first.context)).answer,/university processes/);
});
test('informal capability question',async()=>assert.match((await respond('what u do',never)).answer,/I help with university/));
test('specific fee concern',async()=>assert.match((await respond('I am upset about my tuition fees.',fake('tuition fees and payments','negative'))).answer,/narrow down/));
test('admission document followup',async()=>{
  const first=await respond('How do I apply for admission?',fake());
  assert.match((await respond('what documents',never,undefined,first.context)).answer,/transcripts/);
});
test('semantic complaint classification',async()=>assert.match((await respond('This exchange is going nowhere',fake(SEMANTIC_LABELS[2]))).answer,/wasn't helpful/));
test('context isolation and validation preservation',async()=>{
  const first=await respond('Admission?',fake());
  assert.deepEqual((await respond('',never,undefined,first.context)).context,first.context);
  assert.equal((await respond('hello',never,undefined,initialContext())).context.topic,'');
});
