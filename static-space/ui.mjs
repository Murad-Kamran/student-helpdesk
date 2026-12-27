import { respond, MAX_LENGTH, INVALID_INPUT, UNAVAILABLE } from './logic.mjs';
import { initialContext } from './conversation.mjs';
import { adapter } from './models.mjs';

const byId = id => document.getElementById(id);
const form = byId('form'), question = byId('question'), messages = byId('messages');
const send = byId('send'), clear = byId('clear'), status = byId('status');
const MAX_MESSAGES = 20;
let busy = false;
let context = initialContext();
let requestSerial = 0;

function addMessage(role, text) {
  const message = document.createElement('div');
  message.className = `message ${role}`;
  const name = document.createElement('span');
  name.className = 'who';
  name.textContent = role === 'bot' ? 'Helpdesk' : 'You';
  const body = document.createElement('p');
  body.textContent = text; // Never interpret a user's message as HTML.
  message.append(name, body);
  messages.append(message);
  while (messages.children.length > MAX_MESSAGES) messages.firstElementChild.remove();
  messages.scrollTop = messages.scrollHeight;
}

function setMetric(prefix, label, score) {
  byId(prefix === 'intent' ? 'topic' : 'sentiment').textContent = label;
  byId(`${prefix}-score`).textContent = score == null ? '—' : `${Math.round(score * 100)}% confidence`;
  byId(`${prefix}-bar`).style.width = score == null ? '0%' : `${score * 100}%`;
}
function updateCount() { byId('count').textContent = `${question.value.length} / ${MAX_LENGTH}`; }

function setBusy(value) {
  busy = value;
  send.disabled = value;
  clear.disabled = value;
  question.disabled = value;
  document.querySelectorAll('[data-prompt]').forEach(button => button.disabled = value);
  send.textContent = value ? 'Working…' : 'Send ↗';
}

form.addEventListener('submit', async event => {
  event.preventDefault();
  if (busy) return;
  const input = question.value;
  const request = ++requestSerial;
  setBusy(true);
  status.textContent = 'Checking your question…';
  try {
    const result = await respond(input, adapter, text => {
      if (busy && request === requestSerial) status.textContent = text;
    }, context);
    context = result.context;
    if (result.intent !== INVALID_INPUT) {
      addMessage('user', input.trim());
      question.value = '';
    }
    addMessage('bot', result.answer);
    setMetric('intent', result.intent, result.intentScore);
    setMetric('sentiment', result.sentiment, result.sentimentScore);
    status.textContent = result.intent === UNAVAILABLE ? 'AI unavailable — retry when connected.' :
      result.intent === INVALID_INPUT ? 'Please revise the question.' : 'Analysis complete.';
  } finally {
    setBusy(false);
    updateCount();
    question.focus();
  }
});
question.addEventListener('input', updateCount);
question.addEventListener('keydown', event => {
  if (event.key === 'Enter' && !event.shiftKey) { event.preventDefault(); form.requestSubmit(); }
});
document.querySelectorAll('[data-prompt]').forEach(button => button.addEventListener('click', () => {
  question.value = button.dataset.prompt;
  updateCount();
  question.focus();
}));
clear.addEventListener('click', () => {
  context = initialContext();
  messages.replaceChildren();
  addMessage('bot', "Hi! Ask me about university services.");
  question.value = '';
  setMetric('intent', 'not analyzed', null);
  setMetric('sentiment', 'not analyzed', null);
  status.textContent = 'Ready for a new question.';
  updateCount();
});
