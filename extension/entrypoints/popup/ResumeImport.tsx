import { useEffect, useState } from "react";
import { request, upload } from "../../api";
import { mergeResume, type Profile, type ResumeFields } from "../../profile";

type Stored = { filename: string; created_at: string | null };

export function ResumeImport({
  token,
  profile,
  apply,
}: {
  token: string;
  profile: Profile;
  apply: (profile: Profile) => void;
}) {
  const [file, setFile] = useState<File>();
  const [consent, setConsent] = useState(false);
  const [stored, setStored] = useState<Stored>({
    filename: "",
    created_at: null,
  });
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  async function load() {
    try {
      setStored(await (await request(token, "/ai/resume")).json());
    } catch (e) {
      setMessage(e instanceof Error ? e.message : "Could not load resume.");
    }
  }
  useEffect(() => {
    void load();
  }, [token]);
  async function parse() {
    if (!file) return;
    setBusy(true);
    try {
      const body = new FormData();
      body.append("file", file);
      body.append("consent", String(consent));
      const response = await upload(token, "/ai/resume", body);
      const fields = (await response.json()) as ResumeFields;
      apply(mergeResume(profile, fields));
      setMessage("Resume parsed. Review the profile fields, then save.");
      setConsent(false);
      await load();
    } catch (e) {
      setMessage(e instanceof Error ? e.message : "Could not parse resume.");
    } finally {
      setBusy(false);
    }
  }
  async function remove() {
    setBusy(true);
    try {
      await request(token, "/ai/resume", "DELETE");
      setStored({ filename: "", created_at: null });
      setMessage("Stored resume deleted.");
    } catch (e) {
      setMessage(e instanceof Error ? e.message : "Could not delete resume.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="grid gap-2">
      <details>
        <summary>Import details from a resume</summary>
        <p>
          PDF, TXT or Markdown. Text is extracted locally, then the profile
          fields are suggested by your configured optional AI provider.
        </p>
        <input
          type="file"
          accept=".pdf,.txt,.md,.markdown,application/pdf,text/plain,text/markdown"
          onChange={(e) => setFile(e.target.files?.[0])}
        />
        <label>
          <input
            type="checkbox"
            checked={consent}
            onChange={(e) => setConsent(e.target.checked)}
          />{" "}
          Send this resume text to the configured AI provider for parsing.
        </label>
        <button
          type="button"
          disabled={!file || !consent || busy}
          onClick={() => void parse()}
        >
          Parse resume
        </button>
        {stored.filename && (
          <p>
            Stored resume: {stored.filename}
            {stored.created_at &&
              ` · ${new Date(stored.created_at).toLocaleString()}`}{" "}
            <button type="button" disabled={busy} onClick={() => void remove()}>
              Delete stored resume
            </button>
          </p>
        )}
        <p role="status">{message}</p>
      </details>
    </div>
  );
}
