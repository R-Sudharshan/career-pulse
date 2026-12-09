# CareerPulse

A self-hosted monitor for Greenhouse and Lever job boards. People following the same board share one refresh. Each sees only jobs from their own subscriptions. Rules, matching and notifications work without a provider account or AI key.

### Run locally

From this directory, start PostgreSQL and the API, apply migrations, and build the Chromium popup:

```sh
docker compose up -d --build
```

1. Run `docker compose cp backend:/app/popup ./popup`. In `chrome://extensions`, enable developer mode and load `popup/` as an unpacked extension.
2. Copy `.env.example` to `.env`. Set `EXTENSION_ORIGIN` to `chrome-extension://` followed by the installed extension ID. Run `docker compose up -d` to apply it.
3. Run `docker compose exec backend python -m backend.account`. Paste the printed token into the popup. Use a separate account per person. To invalidate a lost token, rerun the command with `--rotate USER_ID`.
4. Open a `jobs.lever.co`, `boards.greenhouse.io`, or `job-boards.greenhouse.io` company board and click **Add this career page**. Reopen the popup or click **Refresh** to reload the list.

The scheduler checks for due boards every minute and waits at least 30 minutes between attempts. A successful empty board retires its jobs; a failed request or malformed entry leaves the prior snapshot intact. Removing a page stops showing its jobs to that user. Run one backend process per database.

### Find matches

Open **Profile**, enter your roles, skills, locations and pay preferences, then save. **Matches** ranks active jobs from the boards you follow. Expand **Why this score?** to see dimension scores, gaps, pay evidence and hard constraints. Weights and constraints are editable in the profile. Unavailable salary is excluded from the average.

### Receive alerts and digests

In `.env`, configure `SMTP_HOST`, `SMTP_PORT` and `SMTP_FROM` for a STARTTLS mail relay, plus `SMTP_USERNAME` and `SMTP_PASSWORD` if it requires login. For Telegram, set `TELEGRAM_BOT_TOKEN`, start a conversation with the bot and use the numeric chat ID for that conversation. Apply changes with `docker compose up -d`. Credentials stay on the backend.

In **Notifications**, choose a destination and enable alerts, the digest, or both. The sender checks every minute. Alerts default to scores of 85 or higher; the digest groups remaining matches scoring at least 70, once per day from 09:00 UTC. Both thresholds are editable. Enabling delivery includes existing eligible jobs. To stop delivery and remove your address, turn off both modes, clear the destination and save.

Recent deliveries distinguish provider acceptance, a scheduled retry, and an uncertain outcome. Uncertain messages are never resent: avoiding a duplicate can mean missing a notification if the process stops during delivery.

### Use optional AI

AI is off by default and never changes rule scores, ranking or notifications. It adds advisory strengths, gaps and suggestions to rule-qualified matches. Only active, non-disqualified matches scoring at least 70 are considered, with a small per-user limit each minute. Provider failures fall back silently to the stored rule evidence.

Generate a stable encryption key and add it to `.env`, then apply it with `docker compose up -d`:

```sh
docker compose exec backend python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Do not lose or rotate this key without clearing saved provider keys. In **AI**, choose OpenAI, Gemini, Anthropic or local Ollama, enter the model and API key, review the consent notice and enable enrichment. Keys are encrypted at rest, never returned to the popup, and can be removed in the same tab. Provider requests include your profile details and the text of qualifying jobs.

For Ollama, start a local model and set `OLLAMA_URL` if it is not at the Compose host address. No key is required. **Profile → Import details from a resume** accepts PDF, TXT or Markdown, extracts text locally, requires consent before sending it to the configured provider, fills suggested fields into the form for review, and stores the extracted text until you delete it.

### Develop

Use Python 3.12 with uv, and Node 24 for the extension.

```sh
uv sync --python 3.12
uv run pytest
uv run ruff check
uv run ruff format --check
```

In `extension/`, run `npm ci`, `npm run format`, and `npm run build`. The unpacked extension is in `.output/chrome-mv3/`.

See [architecture](docs/ARCHITECTURE.md) and [decisions](docs/DECISIONS.md).
