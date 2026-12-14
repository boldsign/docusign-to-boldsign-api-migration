// Migrated from DocuSign (docusign-esign) to BoldSign (boldsign Node SDK).
// npm uninstall docusign-esign && npm install boldsign
const { TemplateApi, DocumentApi, Role, EmbeddedSendTemplateFormRequest } = require('boldsign');

// BoldSign authenticates with an API key (Settings > API in the BoldSign app).
// No JWT/OAuth grant, user id, private key or accountId is needed.
// Base URL: US region is the default (https://api.boldsign.com);
// use https://api-eu.boldsign.com for EU accounts.
const BASE_PATH = process.env.BOLDSIGN_BASE_PATH || 'https://api.boldsign.com';

function clients() {
  const templateApi = new TemplateApi(BASE_PATH);
  templateApi.setApiKey(process.env.BOLDSIGN_API_KEY);
  const documentApi = new DocumentApi(BASE_PATH);
  documentApi.setApiKey(process.env.BOLDSIGN_API_KEY);
  return { templateApi, documentApi };
}

// `accountId` is kept in the signature for caller compatibility but is unused:
// the BoldSign API key already identifies the account.
async function send(accountId) {
  const { templateApi, documentApi } = clients();

  // DocuSign TemplateRole (matched by roleName) -> BoldSign Role (matched by
  // roleIndex, the 1-based position of the role in the BoldSign template).
  // Make sure index 1 is the "Employee" role in the recreated BoldSign template.
  const role = new Role();
  role.roleIndex = 1;
  role.signerName = 'A';
  role.signerEmail = 'a@b.com';
  // clientUserId has no BoldSign equivalent. For embedded signing, call
  // documentApi.getEmbeddedSignLink(documentId, 'a@b.com', ...) after sending.

  // DocuSign: createEnvelope(status 'created') + createSenderView
  // BoldSign: one call that creates a draft from the template and returns the
  // embedded "send" (sender view) URL.
  const request = new EmbeddedSendTemplateFormRequest();
  request.roles = [role];
  request.redirectUrl = 'https://x'; // was envelopeViewRequest.returnUrl
  // eventNotification: BoldSign has no per-document webhook URL. Register
  // https://x/hook as a webhook in BoldSign (Settings > Webhooks) instead.

  const templateId = 'T1'; // BoldSign template id (templates must be recreated in BoldSign)
  const created = await templateApi.createEmbeddedRequestUrl(templateId, request);
  const documentId = created.documentId;
  const view = { url: created.sendUrl };

  // docusign.Witness: BoldSign has no witness recipient type. If a witness is
  // required, add them as an additional signer role in the template.

  // DocuSign void -> BoldSign revoke. Revoke applies to documents that have
  // been sent; a draft that was never sent should be deleted instead
  // (documentApi.deleteDocument(documentId)).
  await documentApi.revokeDocument(documentId, { message: 'x' });

  return { documentId, view };
}

module.exports = { send };
