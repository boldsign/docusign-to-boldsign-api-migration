<?php
use DocuSign\eSign\Api\EnvelopesApi;
use DocuSign\eSign\Model\Signer;
use DocuSign\eSign\Model\RecipientViewRequest;

function send($accountId, $envelopesApi) {
    $signer = new Signer(['email' => 'a@b.com', 'name' => 'A', 'recipient_id' => '1', 'routing_order' => '1', 'client_user_id' => '1001']);
    $tabs = new \DocuSign\eSign\Model\Tabs(['sign_here_tabs' => [], 'approve_tabs' => []]);
    $env = new \DocuSign\eSign\Model\EnvelopeDefinition(['email_subject' => 'Sign', 'status' => 'created']);
    $summary = $envelopesApi->createEnvelope($accountId, $env);
    $view = $envelopesApi->createRecipientView($accountId, $summary->getEnvelopeId(), new RecipientViewRequest(['return_url' => 'https://x']));
    $sig = $_SERVER['HTTP_X_DOCUSIGN_SIGNATURE_1'];
}
