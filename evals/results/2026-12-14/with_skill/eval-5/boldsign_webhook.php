<?php
/**
 * BoldSign webhook handler (drop-in replacement for a DocuSign Connect listener).
 *
 * Point your BoldSign webhook (BoldSign web app > Settings > Webhooks) at this file,
 * e.g. https://yourapp.com/webhooks/boldsign.php, and subscribe to the events you need.
 *
 * What changed versus DocuSign Connect:
 *   - Payload is always JSON (no Connect XML / envelope "EnvelopeStatus" nodes).
 *   - Authenticity: HMAC-SHA256 in the X-BoldSign-Signature header ("t=<unix>, s0=<hex>[, s1=<hex>]"),
 *     computed over "<t>.<raw body>". Replaces X-DocuSign-Signature-1 / Connect basic auth.
 *   - Event type: $payload['event']['eventType'] (Sent, Viewed, Signed, Completed, Declined, Revoked, ...).
 *   - ID: $payload['data']['documentId'] replaces envelopeId. No accountId.
 *   - There is no per-envelope eventNotification: this one account-level endpoint receives every
 *     document's events. Filter by documentId / metaData if you need to.
 *
 * Configuration (environment variables, never hardcode):
 *   BOLDSIGN_WEBHOOK_SECRET  required, shown when you create the webhook in BoldSign
 *   BOLDSIGN_API_KEY         required only if you download the signed PDF / audit log on Completed
 *   BOLDSIGN_BASE_URL        optional, https://api.boldsign.com (default) or https://eu-api.boldsign.com
 *   BOLDSIGN_STORAGE_DIR     optional, where downloaded PDFs are written (default: sys temp dir)
 *
 * Composer: composer require boldsign/boldsign-php   (only needed for the downloads in onCompleted)
 *
 * Requires PHP 7.4+.
 */

declare(strict_types=1);

// Composer autoload is optional: signature checking below has no SDK dependency.
$autoload = __DIR__ . '/vendor/autoload.php';
if (is_file($autoload)) {
    require_once $autoload;
}

const BOLDSIGN_SIGNATURE_TOLERANCE_SECONDS = 300;

// ---------------------------------------------------------------------------
// Entry point
// ---------------------------------------------------------------------------

if (PHP_SAPI !== 'cli' || getenv('BOLDSIGN_WEBHOOK_FORCE_RUN') === '1') {
    handleBoldSignWebhook();
}

function handleBoldSignWebhook(): void
{
    if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') {
        respond(405, 'Method Not Allowed');
        return;
    }

    $secret = getenv('BOLDSIGN_WEBHOOK_SECRET');
    if ($secret === false || $secret === '') {
        logWebhook('error', 'BOLDSIGN_WEBHOOK_SECRET is not configured');
        respond(500, 'Webhook secret not configured');
        return;
    }

    // Always verify against the raw body, never re-encoded JSON.
    $rawBody = file_get_contents('php://input');
    if ($rawBody === false) {
        $rawBody = '';
    }
    $signatureHeader = $_SERVER['HTTP_X_BOLDSIGN_SIGNATURE'] ?? '';

    if (!verifyBoldSignSignature($rawBody, $signatureHeader, $secret)) {
        logWebhook('warning', 'Rejected webhook: invalid or missing X-BoldSign-Signature');
        respond(401, 'Invalid signature');
        return;
    }

    $payload = json_decode($rawBody, true);
    if (!is_array($payload) || !isset($payload['event']) || !is_array($payload['event'])) {
        logWebhook('warning', 'Rejected webhook: body is not a BoldSign event');
        respond(400, 'Bad payload');
        return;
    }

    $eventId   = (string) ($payload['event']['id'] ?? '');
    $eventType = (string) ($payload['event']['eventType'] ?? '');
    $data      = is_array($payload['data'] ?? null) ? $payload['data'] : [];

    // BoldSign may redeliver an event; make processing idempotent on event.id.
    if ($eventId !== '' && alreadyProcessed($eventId)) {
        respond(200, 'Duplicate ignored');
        return;
    }

    // Acknowledge fast (BoldSign expects a quick 2xx), then do the work.
    // For heavy work, push $payload to a queue here instead and return.
    respond(200, 'OK');
    if (function_exists('fastcgi_finish_request')) {
        fastcgi_finish_request();
    }

    try {
        dispatchBoldSignEvent($eventType, $data, $payload);
        if ($eventId !== '') {
            markProcessed($eventId);
        }
    } catch (Throwable $e) {
        // The 200 has already been sent, so log and alert; a queue with retries is the robust option.
        logWebhook('error', sprintf('Failed to process %s event %s: %s', $eventType, $eventId, $e->getMessage()));
    }
}

// ---------------------------------------------------------------------------
// Signature verification (documented BoldSign HMAC scheme)
// ---------------------------------------------------------------------------

/**
 * Header format: "t=1765432100, s0=<hex>" with an optional "s1=<hex>" during secret rotation.
 * Expected signature: lowercase hex HMAC-SHA256(secret, t . "." . rawBody).
 */
function verifyBoldSignSignature(string $rawBody, string $header, string $secret, ?int $now = null): bool
{
    if ($header === '') {
        return false;
    }

    $timestamp  = null;
    $signatures = [];
    foreach (explode(',', $header) as $part) {
        $kv = explode('=', trim($part), 2);
        if (count($kv) !== 2) {
            continue;
        }
        [$key, $value] = [trim($kv[0]), trim($kv[1])];
        if ($key === 't') {
            $timestamp = $value;
        } elseif ($key === 's0' || $key === 's1') {
            $signatures[] = strtolower($value);
        }
    }

    if ($timestamp === null || !ctype_digit($timestamp) || $signatures === []) {
        return false;
    }

    $now = $now ?? time();
    if (abs($now - (int) $timestamp) > BOLDSIGN_SIGNATURE_TOLERANCE_SECONDS) {
        return false; // replay protection
    }

    $expected = hash_hmac('sha256', $timestamp . '.' . $rawBody, $secret);
    foreach ($signatures as $sig) {
        if (hash_equals($expected, $sig)) {
            return true;
        }
    }
    return false;
}

// ---------------------------------------------------------------------------
// Event dispatch: DocuSign Connect event -> BoldSign eventType
// ---------------------------------------------------------------------------

function dispatchBoldSignEvent(string $eventType, array $data, array $payload): void
{
    $object     = (string) ($data['object'] ?? 'document');
    $documentId = isset($data['documentId']) ? (string) $data['documentId'] : null;

    logWebhook('info', sprintf('BoldSign %s event (%s) for %s', $eventType, $object, $documentId ?? '-'));

    switch ($eventType) {
        case 'Sent':                 // envelope-sent (fires when async send processing finishes)
            onSent($documentId, $data);
            break;
        case 'SendFailed':           // no DocuSign equivalent: sendDocument returned, but the send failed
            onSendFailed($documentId, $data);
            break;
        case 'Viewed':               // envelope-delivered / recipient-delivered
            onViewed($documentId, $data);
            break;
        case 'Signed':               // recipient-completed (one signer finished)
            onSigned($documentId, $data);
            break;
        case 'Completed':            // envelope-completed (all signers finished)
            onCompleted($documentId, $data);
            break;
        case 'Declined':             // envelope-declined / recipient-declined
            onDeclined($documentId, $data);
            break;
        case 'Revoked':              // envelope-voided
            onRevoked($documentId, $data);
            break;
        case 'Expired':              // no DocuSign Connect event
            onExpired($documentId, $data);
            break;
        case 'Reassigned':           // recipient-reassign
            onReassigned($documentId, $data);
            break;
        case 'AuthenticationFailed': // recipient-authenticationfailed
            onAuthenticationFailed($documentId, $data);
            break;
        case 'DeliveryFailed':       // recipient-delivery-failed / bounce
            onDeliveryFailed($documentId, $data);
            break;
        case 'DraftCreated':         // envelope-created (draft)
            updateLocalStatus($documentId, 'Draft', $data);
            break;
        case 'TemplateCreated':      // template-created (template creation is async in BoldSign)
        case 'TemplateCreateFailed':
            // TODO(boldsign-migration): if you created DocuSign templates via API, react here.
            // data.object is "template"; inspect $data for the template identifier.
            logWebhook('info', "Template event $eventType received");
            break;
        case 'SenderIdentityVerified':  // send-on-behalf lifecycle (replaces per-user JWT impersonation)
        case 'SenderIdentityDenied':
        case 'SenderIdentityRevoked':
            // TODO(boldsign-migration): only relevant if you send on behalf of other users (onBehalfOf).
            logWebhook('info', "Sender identity event $eventType received");
            break;
        default:
            // Reminder, Edited, EditFailed, IdentityVerification*, and anything added later.
            logWebhook('info', "Unhandled BoldSign event type: $eventType");
            break;
    }
}

// ---------------------------------------------------------------------------
// Application hooks. Replace the bodies with what your Connect handler did.
// Keep your existing DB columns: store documentId alongside the old envelopeId for history.
// ---------------------------------------------------------------------------

function onSent(?string $documentId, array $data): void
{
    updateLocalStatus($documentId, 'InProgress', $data);   // DocuSign "sent"
}

function onSendFailed(?string $documentId, array $data): void
{
    updateLocalStatus($documentId, 'SendFailed', $data);
    // TODO(boldsign-migration): alert / retry the send. DocuSign createEnvelope failed synchronously;
    // BoldSign can fail after sendDocument already returned a documentId.
}

function onViewed(?string $documentId, array $data): void
{
    updateLocalStatus($documentId, 'InProgress', $data);   // DocuSign "delivered"
}

function onSigned(?string $documentId, array $data): void
{
    // One signer finished; the document stays InProgress until Completed.
    // $data['signerDetails'] lists signers and their individual status.
    updateLocalStatus($documentId, 'InProgress', $data);
}

function onCompleted(?string $documentId, array $data): void
{
    updateLocalStatus($documentId, 'Completed', $data);
    if ($documentId !== null) {
        // Replaces EnvelopesApi::getDocument($accountId, 'combined' | 'certificate', $envelopeId).
        downloadSignedArtifacts($documentId);
    }
}

function onDeclined(?string $documentId, array $data): void
{
    updateLocalStatus($documentId, 'Declined', $data);
}

function onRevoked(?string $documentId, array $data): void
{
    updateLocalStatus($documentId, 'Revoked', $data);      // DocuSign "voided"
}

function onExpired(?string $documentId, array $data): void
{
    updateLocalStatus($documentId, 'Expired', $data);
}

function onReassigned(?string $documentId, array $data): void
{
    logWebhook('info', "Signer reassigned on $documentId");
}

function onAuthenticationFailed(?string $documentId, array $data): void
{
    logWebhook('warning', "Signer authentication failed on $documentId");
}

function onDeliveryFailed(?string $documentId, array $data): void
{
    logWebhook('warning', "Email delivery failed on $documentId");
}

// ---------------------------------------------------------------------------
// BoldSign API calls for Completed (SDK: boldsign/boldsign-php)
// ---------------------------------------------------------------------------

function downloadSignedArtifacts(string $documentId): void
{
    $apiKey = getenv('BOLDSIGN_API_KEY');
    if ($apiKey === false || $apiKey === '' || !class_exists(\BoldSign\Api\DocumentApi::class)) {
        logWebhook('warning', 'Skipping download: BOLDSIGN_API_KEY or boldsign/boldsign-php not available');
        return;
    }

    $config = new \BoldSign\Configuration();
    $config->setApiKey($apiKey);
    $baseUrl = getenv('BOLDSIGN_BASE_URL');
    if ($baseUrl !== false && $baseUrl !== '') {
        $config->setHost($baseUrl);                    // https://eu-api.boldsign.com for EU accounts
    }
    $documentApi = new \BoldSign\Api\DocumentApi($config);

    $dir = getenv('BOLDSIGN_STORAGE_DIR') ?: sys_get_temp_dir();
    $safeId = preg_replace('/[^A-Za-z0-9_-]/', '_', $documentId);

    $pdf = $documentApi->downloadDocument($documentId);     // signed PDF (SplFileObject)
    copyFileObject($pdf, "$dir/$safeId-signed.pdf");

    $audit = $documentApi->downloadAuditLog($documentId);   // audit trail (DocuSign "certificate")
    copyFileObject($audit, "$dir/$safeId-audit.pdf");

    // TODO(boldsign-migration): move these into the storage your Connect handler used (S3, DB blob, ...).
}

function copyFileObject(\SplFileObject $file, string $destination): void
{
    if (!copy($file->getPathname(), $destination)) {
        throw new RuntimeException("Could not write $destination");
    }
}

// ---------------------------------------------------------------------------
// Persistence / infrastructure stubs. Wire these to your app.
// ---------------------------------------------------------------------------

function updateLocalStatus(?string $documentId, string $status, array $data): void
{
    // TODO(boldsign-migration): replace with your DB update, e.g.
    // UPDATE signatures SET status = :status, updated_at = NOW() WHERE boldsign_document_id = :documentId
    // Status values follow BoldSign: Draft, InProgress, Completed, Declined, Revoked, Expired (+ SendFailed here).
    logWebhook('info', sprintf('Document %s -> %s', $documentId ?? '-', $status));
}

function alreadyProcessed(string $eventId): bool
{
    // TODO(boldsign-migration): back this with your DB/cache (unique index on event id) in production.
    return is_file(processedMarkerPath($eventId));
}

function markProcessed(string $eventId): void
{
    @touch(processedMarkerPath($eventId));
}

function processedMarkerPath(string $eventId): string
{
    return sys_get_temp_dir() . '/boldsign-event-' . hash('sha256', $eventId);
}

function logWebhook(string $level, string $message): void
{
    // TODO(boldsign-migration): swap for your logger (Monolog, framework logger, ...).
    error_log('[boldsign-webhook][' . $level . '] ' . $message);
}

function respond(int $status, string $message): void
{
    if (!headers_sent()) {
        http_response_code($status);
        header('Content-Type: text/plain; charset=utf-8');
    }
    echo $message;
}
