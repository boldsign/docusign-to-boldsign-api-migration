<?php
// Checks WebhookUtility from boldsign-php against the scheme in BoldSign/references/webhooks.md:
// HMAC-SHA256(secret, t + "." + body), 300 s tolerance.
//
//   (cd tests/snippets/php && composer install)
//   php tests/webhooks/test_webhook_php.php
require __DIR__ . '/../snippets/php/vendor/autoload.php';

use BoldSign\WebhookUtility;

$secret = 'test-secret';
$body = json_encode(['event' => ['eventType' => 'Completed'], 'data' => ['object' => 'document', 'documentId' => 'D1']]);
$sign = fn($t, $s = 'test-secret', $b = null) => hash_hmac('sha256', $t . '.' . ($b ?? $body), $s);
$now = time();
$old = $now - 3600;

$cases = [
    ['valid signature', "t=$now, s0=" . $sign($now), $body, true],
    ['valid s1 during rotation', "t=$now, s0=" . str_repeat('0', 64) . ", s1=" . $sign($now), $body, true],
    ['wrong secret', "t=$now, s0=" . $sign($now, 'other'), $body, false],
    ['body HMAC without timestamp', "t=$now, s0=" . hash_hmac('sha256', $body, $secret), $body, false],
    ['tampered body', "t=$now, s0=" . $sign($now), str_replace('D1', 'D2', $body), false],
    ['signature older than 300 s', "t=$old, s0=" . $sign($old), $body, false],
];

$fails = 0;
foreach ($cases as [$name, $header, $payload, $want]) {
    try { WebhookUtility::validateSignature($payload, $header, $secret); $got = true; }
    catch (Throwable $e) { $got = false; }
    $ok = $got === $want;
    if (!$ok) $fails++;
    printf("%s %s: %s\n", $ok ? 'ok  ' : 'FAIL', $name, $got ? 'accepted' : 'rejected');
}

$event = WebhookUtility::parseEvent($body);
$type = $event->getEvent()->getEventType();
$ok = $type === 'Completed';
if (!$ok) $fails++;
printf("%s parseEvent eventType = %s\n", $ok ? 'ok  ' : 'FAIL', $type);
exit($fails ? 1 : 0);
