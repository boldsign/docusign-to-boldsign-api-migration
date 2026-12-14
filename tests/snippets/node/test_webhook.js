// Runs the Node.js webhook handler from webhooks.md (compiled to build/wh.js) and sends it
// signed, badly signed and expired requests.
const crypto = require('crypto');
process.env.BOLDSIGN_WEBHOOK_SECRET = 'test-secret';
const app = require('./build/wh.js').default;

const body = JSON.stringify({ event: { eventType: 'Completed' }, data: { object: 'document', documentId: 'D1' } });
const sign = (t, secret = 'test-secret') => crypto.createHmac('sha256', secret).update(`${t}.${body}`).digest('hex');
const now = () => Math.floor(Date.now() / 1000);

const cases = [
  ['valid signature', () => `t=${now()}, s0=${sign(now())}`, 200],
  ['valid signature in s1 (secret rotation)', () => `t=${now()}, s0=${'0'.repeat(64)}, s1=${sign(now())}`, 200],
  ['wrong secret', () => `t=${now()}, s0=${sign(now(), 'other')}`, 401],
  ['body HMAC without timestamp', () => `t=${now()}, s0=${crypto.createHmac('sha256', 'test-secret').update(body).digest('hex')}`, 401],
  ['signature older than 300 s', () => { const t = now() - 3600; return `t=${t}, s0=${sign(t)}`; }, 401],
  ['missing header', () => null, 401],
];

const server = app.listen(0, async () => {
  const port = server.address().port;
  let fails = 0;
  for (const [name, header, want] of cases) {
    const h = header();
    const r = await fetch(`http://127.0.0.1:${port}/webhooks/boldsign`, {
      method: 'POST', body, headers: { 'Content-Type': 'application/json', ...(h ? { 'X-BoldSign-Signature': h } : {}) },
    });
    const ok = r.status === want;
    if (!ok) fails++;
    console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}: ${r.status} (expected ${want})`);
  }
  server.close();
  process.exit(fails ? 1 : 0);
});
