import test from 'node:test';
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
test('admissions response',async()=>assert.equal((await respond('Admissions?',fake())).answer,FAQ['admissions and applications']));
test('negative empathy',async()=>assert.match((await respond('Fees?',fake('tuition fees and payments','negative'))).answer,/I'm sorry/));
test('positive tone',async()=>assert.match((await respond('Fees?',fake('tuition fees and payments','positive'))).answer,/Glad to help/));
test('low confidence fallback',async()=>assert.equal((await respond('Help',fake(undefined,'neutral',.1))).intent,'uncertain'));
test('safe adapter error',async()=>assert.equal((await respond('Help',{classify:async()=>{throw Error('internal');}})).intent,UNAVAILABLE));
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
