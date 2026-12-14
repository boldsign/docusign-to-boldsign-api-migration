# Transcript notes (in order)

1. `find evals/fixtures -type f` and `wc -l`: listed the 13 fixture files.
2. `cat -n` on every fixture file (sorted). Files read:
   - `.env.example`
   - `clean/boldsign_send.ts`
   - `clean/other.py`
   - `csharp/App.csproj`
   - `csharp/EnvelopeService.cs`
   - `java/Sender.java`
   - `java/pom.xml`
   - `node/package.json`
   - `node/send.js`
   - `php/composer.json`
   - `php/send.php`
   - `python/requirements.txt`
   - `python/sign.py`
3. `grep -rniE 'docusign|envelope|InPersonSigner|TemplateRole|Witness|CompositeTemplate|formula_tabs|approve_tabs|requestJWTUserToken|eventNotification'` with a count: 58 matching lines.
4. `grep -rliE docusign`: listed the matching files. The only match in `clean/boldsign_send.ts` was the string 'not docusign', a false positive.
5. Wrote `scan-report.md`, `response.md` and `transcript-notes.md` to evals/results/2026-12-14/baseline/eval-4/.

No live APIs were called, and no restricted paths were read.
