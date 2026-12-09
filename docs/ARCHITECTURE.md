# Monitoring a board

The popup reads the active tab when opened. It submits a career URL with a locally provisioned bearer token. FastAPI resolves the token hash to a user and validates the URL independently of the popup. A source is identified by its ATS and board slug; `user_sources` records who follows it. Removing a subscription changes only that user's list.

APScheduler runs in the single backend process. On each tick it finds subscribed boards due for a refresh. Each attempt advances the polling clock, even on failure. The collector requests a public ATS endpoint through a bounded HTTP reader that validates DNS and connects to an approved address. Redirects repeat the checks. Each ATS converts its complete response to plain job records before the scheduler opens a snapshot transaction.

Within a source, the posting ID (or a fingerprint when absent) identifies a job. New jobs are inserted, changed jobs are updated, returning jobs reopen, and missing jobs become stale. A failed refresh cannot retire jobs. The authenticated job list joins active jobs to the current user's subscriptions.

Later phases consume changes for per-user scoring and notification. These will not run inside the collector. The extension is a client only; closing the browser does not stop monitoring.
