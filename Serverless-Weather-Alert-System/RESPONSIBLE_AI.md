# Responsible AI and Data Protection

This sample uses a foundation model on Amazon Bedrock to write weather-related health advice and
delivers it to individuals by web dashboard or SMS. The included use case is maternal health: the
model receives a recipient's pregnancy or postpartum status, medical conditions, and a temperature
forecast, and returns a message telling that person what to do. Other documented use cases include
public-safety evacuation guidance. These are high-consequence settings. Read this page before you
point the system at real recipients.

## What this sample is and is not

This is a reference architecture that shows how to connect scheduled data, a weather API, a
knowledge base, a model, and a notification channel. It is not a clinical decision-support system,
a medical device, or an emergency alerting authority, and nothing in it has been validated for
those roles. Adopters are responsible for the content their deployment sends and for the review,
controls, and approvals their jurisdiction and institution require.

## Human oversight

AI output must never be the sole basis for a health or safety decision.

- A qualified clinician or program owner reviews the system prompt, the knowledge-base documents,
  and a representative sample of generated messages before any real recipient is messaged, and
  again after any change to the prompt, model, or knowledge base.
- Messages tell recipients how to reach a human: a health facility, a hotline, or a named program
  contact. The sample's prompt includes the facility name for this reason.
- Deployments sample delivered messages on a schedule and route anything unexpected back to the
  reviewing clinician. The delivered-message count and the review log are part of operating the
  system, not optional extras.
- For public-safety use, evacuation and shelter instructions come from the responsible authority as
  pre-approved content. The model may personalize or translate; it does not originate them.

## Guardrails on the model call

Enable Amazon Bedrock Guardrails on the invocation that generates messages. The guardrail should at
minimum:

- Deny topics that amount to diagnosis, medication dosing, or treatment changes. The message may
  say "contact your health worker"; it should not say "take two tablets".
- Apply content filters for harmful, hateful, or sexual content at the default or stricter level.
- Use contextual grounding checks so the message stays within what the retrieved knowledge-base
  passages support, and fail closed to a pre-approved fallback message when the check fails.
- Block prompt-attack patterns. Recipient profile fields enter the prompt from the data store, so
  treat them as untrusted input and keep them delimited from instructions.

The message-generator function reads an optional guardrail identifier and version from its
environment and applies them when present. Create the guardrail in the console or with
infrastructure code, then set `BEDROCK_GUARDRAIL_ID` and `BEDROCK_GUARDRAIL_VERSION` in your shell
before `cdk deploy WeatherAlertComputeStack`. The deploy passes both to the function and grants
`bedrock:ApplyGuardrail` on that one guardrail only. Do this before enabling delivery.

## Disclaimer in every message

Every generated message carries a short closing line stating that it is general information and
not a substitute for advice from a health worker, and telling the recipient where to go with
symptoms or questions. The sample appends this line in code after generation so it cannot be
dropped by the model. Keep it in both English and Swahili, and keep it when you customize the
prompt for another domain.

## Accuracy, bias, and language quality

- Build a small evaluation set of representative profiles and forecasts, including edge cases such
  as multiple medical conditions, missing fields, and extreme temperatures. Run it before each
  release and keep the outputs with the review record.
- Test in every language you deliver. The sample produces English and Swahili. Have a fluent
  reviewer check the Swahili output; machine translation quality differs across languages and a
  message that reads as curt or alarming in one language can cause harm.
- Check that advice quality does not differ by group: by medical condition, by antenatal versus
  postnatal status, by facility, and by language. Record what you checked and what you found.
- Expect hallucination. The model can invent a clinic, a dosage, or a phone number. The grounding
  check and the human review are the controls; do not rely on the prompt alone.

## Data protection and compliance

The recipient table holds health-related personal data: pregnancy and postpartum status, medical
conditions, expected delivery dates, phone numbers, and precise locations. This data is regulated.

- Adopters are responsible for identifying and meeting the laws that apply to them, which may
  include Kenya's Data Protection Act (2019), the EU GDPR, HIPAA in the United States, and the
  messaging-consent rules of the SMS provider and the country of delivery.
- Obtain and record consent to receive SMS health messages, and honor opt-out.
- Minimize: store and pass to the model only the fields the message needs. The sample forwards
  more fields than it uses between stages, which a production deployment should trim.
- Set retention on the recipient table, the queues, and CloudWatch Logs, and do not log message
  content or phone numbers.
- Where HIPAA applies, use HIPAA-eligible services under a Business Associate Addendum with AWS.
- Run this sample only with synthetic data. The example rows and templates in this repository are
  fictional; never commit real recipient records, exports, or screenshots.

Under the AWS shared responsibility model, AWS secures the underlying services; the customer is
responsible for the data, the content the system generates, and compliance of the deployment.

- AWS Responsible AI: https://aws.amazon.com/ai/responsible-ai/
- Amazon Bedrock Guardrails: https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails.html
- Shared responsibility model: https://aws.amazon.com/compliance/shared-responsibility-model/
- AWS compliance programs: https://aws.amazon.com/compliance/programs/
- HIPAA on AWS: https://aws.amazon.com/compliance/hipaa-compliance/

## Before you message real recipients

- [ ] Clinician or program owner has reviewed the prompt, knowledge base, and sample outputs
- [ ] Bedrock Guardrail created and its identifier set on the message-generator function
- [ ] Disclaimer line present in every delivered language
- [ ] Evaluation set run and results kept, including the non-English languages
- [ ] Consent captured and opt-out working
- [ ] Legal and data-protection review completed for the deployment jurisdiction
- [ ] Retention set on table, queues, and logs; no PII in logs confirmed
- [ ] For public safety: content sourced from the responsible authority, not generated
