<?php
/**
 * BoldSign webhook handler (drop-in replacement for a DocuSign Connect listener).
 *
 * BoldSign sends:
 *   - Content-Type: application/json
 *   - X-BoldSign-Event:     event type (e.g. "Completed", "Signed", "Verification")
 *   - X-BoldSign-Signature: "t=<unix timestamp>, s0=<hex HMAC-SHA256>"
 *       HMAC-SHA256( secret, "<timestamp>.<raw request body>" )
 *
 * Body (abridged):
 *   {
 *     "event":    { "id": "...", "created": 1700000000, "eventType": "Completed",
 *                   "clientId": null, "environment": "Live" },
 *     "data":     { "object": "document", "documentId": "...", "messageTitle": "...",
 *                   "status": "Completed", "senderDetail": {...},
 *                   "signerDetails": [ { "signerEmail": "...", "status": "Completed", ... } ],
 *                   "labels": [...], "metaData": {...}, ... },
 *     "document": null
 *   }
 *
 * Configuration (environment variables):
 *   BOLDSIGN_WEBHOOK_SECRET   Signing secret shown when you create the webhook in
 *                             BoldSign (Settings > API > Webhooks).
 *   BOLDSIGN_API_KEY          API key, only needed to download completed PDFs / audit logs.
 *   BOLDSIGN_API_BASE         Optional. Defaults to https://api.boldsign.com
 *                             (use https://eu-api.boldsign.com etc. for other regions).
 *   BOLDSIGN_STORAGE_DIR      Optional. Where downloaded PDFs are written.
 *   BOLDSIGN_SIGNATURE_TOLERANCE  Optional. Max age (seconds) of a signed request. Default 300.
 *
 * Requirements: PHP 7.4+ with the curl and json extensions.
 */

declare(strict_types=1);

// ---------------------------------------------------------------------------
// Configuration
// ---------------------------------------------------------------------------

$config = [
    'secret'      => getenv('BOLDSIGN_WEBHOOK_SECRET') ?: '',
    'api_key'     => getenv('BOLDSIGN_API_KEY') ?: '',
    'api_base'    => rtrim(getenv('BOLDSIGN_API_BASE') ?: 'https://api.boldsign.com', '/'),
    'storage_dir' => getenv('BOLDSIGN_STORAGE_DIR') ?: (__DIR__ . '/signed-documents'),
    'tolerance'   => (int) (getenv('BOLDSIGN_SIGNATURE_TOLERANCE') ?: 300),
];

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function respond(int $status, string $message = ''): void
{
    http_response_code($status);
    header('Content-Type: text/plain; charset=utf-8');
    echo $message;
}

function log_event(string $message, array $context = []): void
{
    error_log('[boldsign-webhook] ' . $message . ($context ? ' ' . json_encode($context) : ''));
}

/**
 * Verify the X-BoldSign-Signature header.
 * Header format: "t=1700000000, s0=abcdef..." (more sN= entries may appear during secret rotation).
 */
function verify_boldsign_signature(string $rawBody, string $header, string $secret, int $tolerance): bool
{
    if ($secret === '' || $header === '') {
        return false;
    }

    $timestamp  = null;
    $signatures = [];
    foreach (explode(',', $header) as $part) {
        $kv = explode('=', trim($part), 2);
        if (count($kv) !== 2) {
            continue;
        }
        [$k, $v] = $kv;
        if ($k === 't') {
            $timestamp = $v;
        } elseif (preg_match('/^s\d+$/', $k)) {
            $signatures[] = strtolower($v);
        }
    }

    if ($timestamp === null || !ctype_digit($timestamp) || !$signatures) {
        return false;
    }

    // Replay protection.
    if ($tolerance > 0 && abs(time() - (int) $timestamp) > $tolerance) {
        return false;
    }

    $expected = hash_hmac('sha256', $timestamp . '.' . $rawBody, $secret);
    foreach ($signatures as $sig) {
        if (hash_equals($expected, $sig)) {
            return true;
        }
    }
    return false;
}

/**
 * Download a file from the BoldSign API. Returns the bytes or null on failure.
 */
function boldsign_download(array $config, string $path, array $query): ?string
{
    if ($config['api_key'] === '') {
        log_event('BOLDSIGN_API_KEY not set; skipping download', ['path' => $path]);
        return null;
    }

    $url = $config['api_base'] . $path . '?' . http_build_query($query);
    $ch  = curl_init($url);
    curl_setopt_array($ch, [
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_FOLLOWLOCATION => true,
        CURLOPT_TIMEOUT        => 60,
        CURLOPT_HTTPHEADER     => [
            'X-API-KEY: ' . $config['api_key'],
            'Accept: application/pdf',
        ],
    ]);
    $body   = curl_exec($ch);
    $status = (int) curl_getinfo($ch, CURLINFO_HTTP_CODE);
    $err    = curl_error($ch);
    curl_close($ch);

    if ($body === false || $status !== 200) {
        log_event('Download failed', ['url' => $url, 'status' => $status, 'error' => $err]);
        return null;
    }
    return $body;
}

function save_file(array $config, string $filename, string $bytes): void
{
    if (!is_dir($config['storage_dir']) && !mkdir($config['storage_dir'], 0750, true) && !is_dir($config['storage_dir'])) {
        throw new RuntimeException('Cannot create storage dir ' . $config['storage_dir']);
    }
    $safe = preg_replace('/[^A-Za-z0-9._-]/', '_', $filename);
    file_put_contents($config['storage_dir'] . DIRECTORY_SEPARATOR . $safe, $bytes);
}

/**
 * Idempotency: BoldSign retries on non-2xx/timeouts, so the same event.id can arrive
 * more than once. Replace this file-based store with your database in production.
 */
function already_processed(array $config, string $eventId): bool
{
    if ($eventId === '') {
        return false;
    }
    $dir = $config['storage_dir'] . DIRECTORY_SEPARATOR . '.events';
    if (!is_dir($dir)) {
        @mkdir($dir, 0750, true);
    }
    $marker = $dir . DIRECTORY_SEPARATOR . preg_replace('/[^A-Za-z0-9_-]/', '_', $eventId);
    // 'x' mode fails if the file exists -> atomic "insert if not exists".
    $fh = @fopen($marker, 'x');
    if ($fh === false) {
        return true;
    }
    fclose($fh);
    return false;
}

// ---------------------------------------------------------------------------
// Business logic hooks — map your old DocuSign Connect branches here.
//
//   DocuSign envelope status / event   ->  BoldSign eventType
//   envelope-sent       / "sent"       ->  Sent
//   envelope-delivered  / "delivered"  ->  Viewed (per signer)
//   recipient-completed                ->  Signed (per signer)
//   envelope-completed  / "completed"  ->  Completed
//   envelope-declined   / "declined"   ->  Declined
//   envelope-voided     / "voided"     ->  Revoked
//   recipient-reassign                 ->  Reassigned
//   (expiration)                       ->  Expired
//   recipient-autoresponded / bounce   ->  DeliveryFailed
//   recipient-authenticationfailed     ->  AuthenticationFailed
//   envelopeId                         ->  data.documentId
//   envelope custom fields             ->  data.metaData / data.labels
// ---------------------------------------------------------------------------

function on_document_sent(array $doc): void
{
    log_event('Document sent', ['documentId' => $doc['documentId'] ?? null]);
    // TODO: mark record as "out for signature".
}

function on_document_viewed(array $doc): void
{
    log_event('Document viewed', ['documentId' => $doc['documentId'] ?? null]);
}

function on_document_signed(array $doc): void
{
    // Fired each time one signer finishes; the document may still be in progress.
    $signed = array_values(array_filter(
        $doc['signerDetails'] ?? [],
        static fn($s) => strcasecmp((string) ($s['status'] ?? ''), 'Completed') === 0
    ));
    log_event('Signer completed', [
        'documentId' => $doc['documentId'] ?? null,
        'signed'     => array_map(static fn($s) => $s['signerEmail'] ?? null, $signed),
    ]);
}

function on_document_completed(array $config, array $doc): void
{
    $documentId = (string) ($doc['documentId'] ?? '');
    log_event('Document completed', ['documentId' => $documentId]);

    // Equivalent of DocuSign's "include documents" in Connect: BoldSign does not embed
    // the PDF in the webhook, so fetch it via the API.
    $pdf = boldsign_download($config, '/v1/document/download', ['documentId' => $documentId]);
    if ($pdf !== null) {
        save_file($config, $documentId . '.pdf', $pdf);
    }

    // Equivalent of the DocuSign certificate of completion.
    $audit = boldsign_download($config, '/v1/document/downloadAuditLog', ['documentId' => $documentId]);
    if ($audit !== null) {
        save_file($config, $documentId . '-audit.pdf', $audit);
    }

    // TODO: mark record as fully executed in your system.
}

function on_document_declined(array $doc): void
{
    log_event('Document declined', ['documentId' => $doc['documentId'] ?? null]);
    // TODO: decline reason is available per signer in signerDetails[].
}

function on_document_revoked(array $doc): void
{
    log_event('Document revoked', ['documentId' => $doc['documentId'] ?? null]);
}

function on_document_expired(array $doc): void
{
    log_event('Document expired', ['documentId' => $doc['documentId'] ?? null]);
}

function on_document_problem(string $eventType, array $doc): void
{
    log_event('Document problem: ' . $eventType, ['documentId' => $doc['documentId'] ?? null]);
}

// ---------------------------------------------------------------------------
// Request handling
// ---------------------------------------------------------------------------

if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') {
    header('Allow: POST');
    respond(405, 'Method Not Allowed');
    exit;
}

$rawBody = file_get_contents('php://input');
if ($rawBody === false || $rawBody === '') {
    respond(400, 'Empty body');
    exit;
}

$headerEvent = $_SERVER['HTTP_X_BOLDSIGN_EVENT'] ?? '';
$sigHeader   = $_SERVER['HTTP_X_BOLDSIGN_SIGNATURE'] ?? '';

$payload = json_decode($rawBody, true);
if (!is_array($payload)) {
    respond(400, 'Invalid JSON');
    exit;
}

$eventType = (string) ($payload['event']['eventType'] ?? $headerEvent);

// BoldSign sends a "Verification" event when you save the webhook URL in the dashboard.
// Just answer 200 so the URL is accepted.
if (strcasecmp($eventType, 'Verification') === 0) {
    respond(200, 'OK');
    exit;
}

if (!verify_boldsign_signature($rawBody, $sigHeader, $config['secret'], $config['tolerance'])) {
    log_event('Signature verification failed', ['event' => $eventType]);
    respond(401, 'Invalid signature');
    exit;
}

$eventId = (string) ($payload['event']['id'] ?? '');
$data    = is_array($payload['data'] ?? null) ? $payload['data'] : [];

// Only document events are handled here; template/sender-identity events are acknowledged.
if (($data['object'] ?? 'document') !== 'document') {
    respond(200, 'Ignored');
    exit;
}

if (already_processed($config, $eventId)) {
    respond(200, 'Duplicate');
    exit;
}

try {
    switch ($eventType) {
        case 'Sent':
            on_document_sent($data);
            break;
        case 'Viewed':
            on_document_viewed($data);
            break;
        case 'Signed':
            on_document_signed($data);
            break;
        case 'Completed':
            on_document_completed($config, $data);
            break;
        case 'Declined':
            on_document_declined($data);
            break;
        case 'Revoked':
            on_document_revoked($data);
            break;
        case 'Expired':
            on_document_expired($data);
            break;
        case 'DeliveryFailed':
        case 'AuthenticationFailed':
        case 'SendFailed':
        case 'Reassigned':
            on_document_problem($eventType, $data);
            break;
        default:
            log_event('Unhandled event type', ['event' => $eventType]);
            break;
    }
} catch (Throwable $e) {
    log_event('Handler error', ['event' => $eventType, 'error' => $e->getMessage()]);
    // Allow BoldSign to retry: remove the idempotency marker and return 500.
    $marker = $config['storage_dir'] . '/.events/' . preg_replace('/[^A-Za-z0-9_-]/', '_', $eventId);
    if ($eventId !== '' && is_file($marker)) {
        @unlink($marker);
    }
    respond(500, 'Error');
    exit;
}

respond(200, 'OK');
