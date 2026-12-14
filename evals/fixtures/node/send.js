const docusign = require('docusign-esign');
async function send(accountId) {
  const dsApiClient = new docusign.ApiClient();
  dsApiClient.setBasePath('https://demo.docusign.net/restapi');
  const results = await dsApiClient.requestJWTUserToken(process.env.DOCUSIGN_INTEGRATION_KEY, userId, ['signature'], key, 3600);
  const envelopesApi = new docusign.EnvelopesApi(dsApiClient);
  const role = docusign.TemplateRole.constructFromObject({ email: 'a@b.com', name: 'A', roleName: 'Employee', clientUserId: '1001' });
  const env = new docusign.EnvelopeDefinition();
  env.templateId = 'T1';
  env.templateRoles = [role];
  env.status = 'created';
  env.eventNotification = { url: 'https://x/hook' };
  const r = await envelopesApi.createEnvelope(accountId, { envelopeDefinition: env });
  const view = await envelopesApi.createSenderView(accountId, r.envelopeId, { envelopeViewRequest: { returnUrl: 'https://x' } });
  const witness = docusign.Witness.constructFromObject({ name: 'W' });
  await envelopesApi.update(accountId, r.envelopeId, { envelope: { status: 'voided', voidedReason: 'x' } });
}
