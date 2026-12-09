# Monitoring a board

The popup reads the active tab when opened. It submits a career URL with a locally provisioned bearer token. FastAPI resolves the token hash to a user and validates the URL independently of the popup. A source is identified by its ATS and board slug; `user_sources` records who follows it. Removing a subscription changes only that user's list.

APScheduler runs in the single backend process. On each tick it finds subscribed boards due for a refresh. Each attempt advances the polling clock, even on failure. The collector requests a public ATS endpoint through a bounded HTTP reader that validates DNS and connects to an approved address. Redirects repeat the checks. Each ATS converts its complete response to plain job records before the scheduler opens a snapshot transaction.

Within a source, the posting ID (or a fingerprint when absent) identifies a job. New jobs are inserted, changed jobs are updated, returning jobs reopen, and missing jobs become stale. A failed refresh cannot retire jobs. The authenticated job list joins active jobs to the current user's subscriptions.

Reconciliation returns new, changed and reopened jobs. In the same transaction, matching writes a score and its evidence for each subscribed profile. Subscribing to an existing board backfills its active jobs; saving a profile recalculates only that user's subscribed jobs. Source row locks serialize these updates with snapshot writes. Match queries enforce both user ownership and current subscription, and exclude stale jobs.

Rule functions take posting evidence and profile values without touching the database or network. The extension displays the stored breakdown and recommendation. Closing the browser does not stop monitoring or matching.

A separate scheduler tick reads opt-in notification preferences and eligible stored matches. It locks one user's settings, claims user/job pairs and records the digest date before releasing the transaction and sending. SMTP and Telegram report acceptance, known refusal or uncertainty. Only known failures can be claimed again. History is scoped to the authenticated account.

Optional AI is another independent tick. It reads enabled and consented provider settings, then selects active, non-disqualified matches scoring at least 70 that have no current insight. Calls happen outside database transactions; the attempt is claimed first so failures back off. A successful result is written only while the job hash and claim still match. Rule scores, ranking and notifications never depend on provider output. Provider keys are encrypted with a deployment-held Fernet key and are never returned. Resume imports extract PDF or text locally, require per-upload consent, and store only the extracted text so it can be deleted.
