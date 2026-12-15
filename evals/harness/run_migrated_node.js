// Usage: node evals/harness/run_migrated_node.js path/to/migrated/send.js  (run where boldsign@4.0.0 is installed,
// for example NODE_PATH=tests/snippets/node/node_modules)
// Load a migrated file, replace every BoldSign API method with a stub that records the call,
// then run the exported send(). A method that does not exist in the SDK throws TypeError.
const path = require('path');
const bs = require('boldsign');
const calls = [];
for (const [name, cls] of Object.entries(bs)) {
  if (!/Api$/.test(name) || typeof cls !== 'function') continue;
  for (const m of Object.getOwnPropertyNames(cls.prototype)) {
    const d = Object.getOwnPropertyDescriptor(cls.prototype, m);
    if (m === 'constructor' || typeof d.value !== 'function' || /^(setApiKey|setDefaultAuthentication|addInterceptor)$/.test(m)) continue;
    cls.prototype[m] = async function (...a) { calls.push(`${name}.${m}(${a.length} args)`);
      return { roles: [{ name: 'Employee', index: 1 }], documentId: 'D1', sendUrl: 'https://s', signLink: 'https://l' }; };
  }
}
process.env.BOLDSIGN_API_KEY = 'dummy';
const mod = require(path.resolve(process.argv[2]));
(async () => {
  try { await (mod.send || mod.default)('ACCOUNT'); console.log('RUN OK'); }
  catch (e) { console.log('RUN FAIL:', e.message); }
  console.log(calls.join('\n'));
})();
