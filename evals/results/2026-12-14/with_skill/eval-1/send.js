const {
  TemplateApi,
  DocumentApi,
  Role,
  EmbeddedSendTemplateFormRequest,
  RevokeDocument,
} = require('boldsign');

// BOLDSIGN_BASE_URL: https://api.boldsign.com (US) or https://eu-api.boldsign.com (EU)
const BASE_URL = process.env.BOLDSIGN_BASE_URL || 'https://api.boldsign.com';

// TODO(boldsign-migration): DocuSign template IDs do not carry over. Recreate template 'T1'
// in BoldSign and put the new BoldSign template ID here (or in BOLDSIGN_TEMPLATE_ID).
const TEMPLATE_ID = process.env.BOLDSIGN_TEMPLATE_ID || 'T1';

function createClients() {
  const apiKey = process.env.BOLDSIGN_API_KEY;
  if (!apiKey) throw new Error('BOLDSIGN_API_KEY is not set');

  const templateApi = new TemplateApi(BASE_URL);
  templateApi.setApiKey(apiKey);
  const documentApi = new DocumentApi(BASE_URL);
  documentApi.setApiKey(apiKey);
  return { templateApi, documentApi };
}

// DocuSign TemplateRole.roleName -> BoldSign Role.roleIndex (1 to 50).
// Cached so the template is only looked up once per process.
const roleIndexCache = new Map();
async function roleIndexFor(templateApi, templateId, roleName) {
  const cacheKey = `${templateId}:${roleName.toLowerCase()}`;
  if (roleIndexCache.has(cacheKey)) return roleIndexCache.get(cacheKey);

  const props = await templateApi.getProperties(templateId);
  const match = (props.roles || []).find(
    (r) => (r.name || '').toLowerCase() === roleName.toLowerCase(),
  );
  if (!match || !match.index) {
    throw new Error(`Role "${roleName}" not found in template ${templateId}`);
  }
  roleIndexCache.set(cacheKey, match.index);
  return match.index;
}

// accountId is no longer needed: BoldSign takes the account from the API key.
async function send() {
  const { templateApi, documentApi } = createClients();

  // TemplateRole -> Role. clientUserId has no equivalent and is removed; to sign in your app,
  // call documentApi.getEmbeddedSignLink(documentId, 'a@b.com', ...) after the document is sent.
  const role = new Role();
  role.roleIndex = await roleIndexFor(templateApi, TEMPLATE_ID, 'Employee');
  role.signerName = 'A';
  role.signerEmail = 'a@b.com';
  role.signerType = Role.SignerTypeEnum.Signer;

  // EnvelopeDefinition with status 'created' + createSenderView
  // -> one call: createEmbeddedRequestUrlTemplate creates a Draft document from the template
  //    and returns the embedded sending URL (sendUrl) for it.
  const req = new EmbeddedSendTemplateFormRequest();
  req.roles = [role];
  req.redirectUrl = 'https://x';  // DocuSign returnUrl
  req.showToolbar = true;
  req.showSaveButton = true;      // sender can keep it as a draft
  req.showSendButton = true;
  // DocuSign does not email recipients that have a clientUserId. BoldSign emails every
  // recipient unless disableEmails is true (applies to ALL recipients on the document).
  req.disableEmails = true;

  // eventNotification ({ url: 'https://x/hook' }) removed: BoldSign has no per-document webhook.
  // TODO(boldsign-migration): register https://x/hook once as an account-level webhook in
  // BoldSign (Settings > Webhooks), store its secret in BOLDSIGN_WEBHOOK_SECRET and verify the
  // X-BoldSign-Signature header in the handler. Filter events by documentId.

  const r = await templateApi.createEmbeddedRequestUrlTemplate(TEMPLATE_ID, req);
  const view = { url: r.sendUrl }; // same shape as DocuSign's sender view result

  // TODO(boldsign-migration): DocuSign Witness recipient has no BoldSign equivalent.
  // It was constructed but never added to the envelope in the original code, so it is
  // omitted here. If a witness is needed, redesign the flow (e.g. an extra Signer role
  // on the template).

  // Void -> revoke (DocuSign 'voided' becomes BoldSign status 'Revoked').
  // TODO(boldsign-migration): this runs immediately after the draft is created. A draft that
  // has not been sent yet is normally discarded with documentApi.deleteDocument(documentId)
  // rather than revoked; confirm which state the document is in at this point.
  const revoke = new RevokeDocument();
  revoke.message = 'x'; // DocuSign voidedReason
  await documentApi.revokeDocument(r.documentId, revoke);
}

module.exports = { send };
