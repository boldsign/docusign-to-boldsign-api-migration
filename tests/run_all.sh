#!/usr/bin/env bash
# Runs every test suite for the migration skill. Run from the repository root:
#   bash tests/run_all.sh
# Needs: Python 3.8+, Node 18+, .NET 8 SDK, JDK 11+ with Maven, PHP 8.1+ with Composer.
# A suite whose tools are missing is reported as SKIPPED, not as passed.
# Works on Linux, macOS and Windows (Git Bash). Set PYTHON to choose the interpreter,
# for example PYTHON=.venv/Scripts/python.exe on Windows.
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

# Pick a Python that really runs. On Windows, "python3" is often a Microsoft Store
# stub that exists on PATH but only prints an error, so test by running it.
PY=""
for c in ${PYTHON:-} python3 python py; do
  if "$c" -c "import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)" >/dev/null 2>&1; then
    PY=$c; break
  fi
done
export PY

# Java classpath separator: ";" on Windows, ":" elsewhere.
case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*) CPSEP=";" ;;
  *) CPSEP=":" ;;
esac
export CPSEP

if [ -z "$PY" ]; then
  skip "Scanner tests, snippet builds and Python suites" "Python 3.8+"
else
  echo "Using Python: $PY ($("$PY" --version 2>&1))"
  run "Scanner tests" "$PY" -m unittest discover -s tests/scanner -v

  if "$PY" -c "import boldsign" 2>/dev/null; then
    run "Python snippets (python.md)" "$PY" tests/snippets/python/check_snippets.py
    run "Python webhook (WebhookUtility)" "$PY" -m unittest tests/webhooks/test_webhook_python.py -v
  else
    skip "Python snippets and webhook" "boldsign package (pip install -r tests/snippets/python/requirements.txt)"
  fi
fi

if [ -n "$PY" ] && have npm; then
  run "Node snippets (nodejs.md, tsc --strict) and webhook handler" bash -c '
    cd tests/snippets/node &&
    npm install --silent &&
    "$PY" build.py &&
    npx --no-install tsc -p tsconfig.json &&
    node test_webhook.js'
else
  skip "Node snippets" "npm or Python"
fi

if [ -n "$PY" ] && have mvn && have javac; then
  run "Java snippets (java.md, javac) and webhook (WebhookUtility)" bash -c '
    cd tests/snippets/java &&
    mvn -q dependency:copy-dependencies -DoutputDirectory=lib &&
    "$PY" build.py &&
    javac -d out -cp "lib/*" Check.java WebhookTest.java &&
    java -cp "out${CPSEP}lib/*" WebhookTest'
else
  skip "Java snippets" "mvn, javac or Python"
fi

if [ -n "$PY" ] && have dotnet; then
  run "C# snippets (csharp.md, dotnet build) and webhook handler" bash -c '
    cd tests/snippets/csharp &&
    "$PY" build.py &&
    dotnet build -nologo -v q &&
    dotnet run --no-build'
else
  skip "C# snippets" "dotnet or Python"
fi

if [ -n "$PY" ] && have composer && have php; then
  run "PHP snippets (php.md)" bash -c 'cd tests/snippets/php && composer install -q && "$PY" build.py && php check.php'
  run "PHP webhook (WebhookUtility)" php tests/webhooks/test_webhook_php.php
else
  skip "PHP snippets and webhook" "composer, php or Python"
fi

echo; echo "=== Summary"
printf '%s\n' "${results[@]}"
printf '%s\n' "${results[@]}" | grep -q '^FAIL' && exit 1 || exit 0
