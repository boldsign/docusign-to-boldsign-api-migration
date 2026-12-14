#!/usr/bin/env bash
# Runs every test suite for the migration skill. Run from the repository root:
#   bash tests/run_all.sh
# Needs: Python 3.8+, Node 18+, JDK 11+ with Maven, PHP 8.1+ with Composer.
# A suite whose tools are missing is reported as SKIPPED, not as passed.
set -u
cd "$(dirname "$0")/.."
ROOT=$(pwd)
results=()

run() {  # name, command
  local name=$1; shift
  echo; echo "=== $name"
  if ( "$@" ); then results+=("PASS     $name"); else results+=("FAIL     $name"); fi
}
skip() { results+=("SKIPPED  $1 ($2 not found)"); }
have() { command -v "$1" >/dev/null 2>&1; }

run "Scanner tests" python3 -m unittest discover -s tests/scanner -v

if python3 -c "import boldsign" 2>/dev/null; then
  run "Python snippets (python.md)" python3 tests/snippets/python/check_snippets.py
  run "Python webhook (WebhookUtility)" python3 -m unittest tests/webhooks/test_webhook_python.py -v
else
  skip "Python snippets and webhook" "boldsign package (pip install -r tests/snippets/python/requirements.txt)"
fi

if have npm; then
  run "Node snippets (nodejs.md, tsc --strict) and webhook handler" bash -c "cd tests/snippets/node && npm install --silent && npm run --silent check"
else
  skip "Node snippets" "npm"
fi

if have mvn && have javac; then
  run "Java snippets (java.md, javac) and webhook (WebhookUtility)" bash -c '
    cd tests/snippets/java &&
    mvn -q dependency:copy-dependencies -DoutputDirectory=lib &&
    python3 build.py &&
    javac -d out -cp "lib/*" Check.java WebhookTest.java &&
    java -cp "out:lib/*" WebhookTest'
else
  skip "Java snippets" "mvn or javac"
fi

if have composer && have php; then
  run "PHP snippets (php.md)" bash -c "cd tests/snippets/php && composer install -q && python3 build.py && php check.php"
  run "PHP webhook (WebhookUtility)" php tests/webhooks/test_webhook_php.php
else
  skip "PHP snippets and webhook" "composer or php"
fi

echo; echo "=== Summary"
printf '%s\n' "${results[@]}"
printf '%s\n' "${results[@]}" | grep -q '^FAIL' && exit 1 || exit 0
