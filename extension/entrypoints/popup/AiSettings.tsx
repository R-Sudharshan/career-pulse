import { useEffect, useState } from "react";
import { request } from "../../api";

type Provider = "openai" | "gemini" | "anthropic" | "ollama";
type Settings = {
  provider: Provider;
  model: string;
  enabled: boolean;
  consent: boolean;
  has_key: boolean;
};
const EMPTY: Settings = {
  provider: "openai",
  model: "",
  enabled: false,
  consent: false,
  has_key: false,
};
const PROVIDERS: { value: Provider; label: string; hint: string }[] = [
  { value: "openai", label: "OpenAI", hint: "gpt-4.1-mini" },
  { value: "gemini", label: "Google Gemini", hint: "gemini-2.5-flash" },
  { value: "anthropic", label: "Anthropic", hint: "claude-sonnet-4" },
  { value: "ollama", label: "Local Ollama", hint: "llama3.2" },
];

export function AiSettings({ token }: { token: string }) {
  const [settings, setSettings] = useState<Settings>();
  const [key, setKey] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    request(token, "/ai/settings")
      .then((r) => r.json())
      .then(setSettings)
      .catch((e) => setMessage(e.message));
  }, [token]);
  async function save() {
    if (!settings) return;
    if (!settings.model.trim()) {
      setMessage("Enter a model name.");
      return;
    }
    if (
      settings.enabled &&
      settings.provider !== "ollama" &&
      !settings.has_key &&
      !key.trim()
    ) {
      setMessage("Enter an API key for this provider.");
      return;
    }
    setBusy(true);
    try {
      const response = await request(token, "/ai/settings", "PUT", {
        provider: settings.provider,
        model: settings.model,
        enabled: settings.enabled,
        consent: settings.consent,
        ...(key.trim() && { api_key: key.trim() }),
      });
      setSettings(await response.json());
      setKey("");
      setMessage("AI settings saved.");
    } catch (e) {
      setMessage(
        e instanceof Error ? e.message : "Could not save AI settings.",
      );
    } finally {
      setBusy(false);
    }
  }
  async function removeKey() {
    if (!settings) return;
    setBusy(true);
    try {
      const response = await request(token, "/ai/settings", "PUT", {
        provider: settings.provider,
        model: settings.model,
        enabled: false,
        consent: false,
        api_key: "",
      });
      setSettings(await response.json());
      setKey("");
      setMessage("Saved key removed and AI enrichment disabled.");
    } catch (e) {
      setMessage(e instanceof Error ? e.message : "Could not remove the key.");
    } finally {
      setBusy(false);
    }
  }
  if (!settings)
    return <p role="status">{message || "Loading AI settings…"}</p>;
  const current = PROVIDERS.find((item) => item.value === settings.provider);
  return (
    <div className="grid gap-2">
      <p>
        AI is optional. Rule scores, ranking and notifications work without it.
      </p>
      <label>
        Provider
        <select
          value={settings.provider}
          onChange={(e) => {
            setKey("");
            setSettings({
              ...settings,
              provider: e.target.value as Provider,
              has_key: false,
            });
          }}
        >
          {PROVIDERS.map((provider) => (
            <option key={provider.value} value={provider.value}>
              {provider.label}
            </option>
          ))}
        </select>
      </label>
      <label>
        Model
        <input
          required
          maxLength={100}
          placeholder={current?.hint}
          value={settings.model}
          onChange={(e) => setSettings({ ...settings, model: e.target.value })}
        />
      </label>
      {settings.provider !== "ollama" && (
        <label>
          API key
          <input
            type="password"
            maxLength={2000}
            placeholder={
              settings.has_key
                ? "Saved key — leave blank to keep"
                : "Provider API key"
            }
            value={key}
            onChange={(e) => setKey(e.target.value)}
          />
        </label>
      )}
      <label>
        <input
          type="checkbox"
          checked={settings.consent}
          onChange={(e) =>
            setSettings({
              ...settings,
              consent: e.target.checked,
              enabled: e.target.checked && settings.enabled,
            })
          }
        />{" "}
        Allow matched job text and profile details to be sent to this provider.
      </label>
      <label>
        <input
          type="checkbox"
          checked={settings.enabled}
          disabled={!settings.consent}
          onChange={(e) =>
            setSettings({ ...settings, enabled: e.target.checked })
          }
        />{" "}
        Generate optional AI insights for relevant matches
      </label>
      {settings.provider === "ollama" && (
        <p>
          Ollama runs locally. Set <code>OLLAMA_URL</code> on the backend if it
          is not at the default address.
        </p>
      )}
      <button type="button" disabled={busy} onClick={() => void save()}>
        Save AI settings
      </button>
      {settings.has_key && (
        <button type="button" disabled={busy} onClick={() => void removeKey()}>
          Remove saved key
        </button>
      )}
      <p role="status">{message}</p>
    </div>
  );
}
