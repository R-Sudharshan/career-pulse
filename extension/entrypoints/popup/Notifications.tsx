import { useEffect, useState, type FormEvent } from "react";
import { request } from "../../api";

type Settings = {
  channel: "email" | "telegram";
  destination: string;
  alerts: boolean;
  digest: boolean;
  alert_threshold: number;
  digest_threshold: number;
};
type Delivery = {
  title: string;
  kind: string;
  channel: string;
  status: string;
  attempted_at: string;
};

export function Notifications({ token }: { token: string }) {
  const [prefs, setPrefs] = useState<Settings>();
  const [history, setHistory] = useState<Delivery[]>([]);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    Promise.all([
      request(token, "/notifications/settings").then((r) => r.json()),
      request(token, "/notifications").then((r) => r.json()),
    ])
      .then(([settings, rows]) => {
        setPrefs(settings);
        setHistory(rows);
      })
      .catch((e) => setMessage(e.message));
  }, [token]);
  async function save(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    try {
      await request(token, "/notifications/settings", "PUT", prefs);
      setMessage("Notification settings saved.");
    } catch (e) {
      setMessage(e instanceof Error ? e.message : "Could not save settings.");
    } finally {
      setBusy(false);
    }
  }
  if (!prefs) return <p role="status">{message || "Loading notifications…"}</p>;
  return (
    <>
      <form className="profile grid gap-2" onSubmit={save}>
        <label>
          Delivery channel
          <select
            value={prefs.channel}
            onChange={(e) =>
              setPrefs({
                ...prefs,
                channel: e.target.value as Settings["channel"],
                destination: "",
              })
            }
          >
            <option value="email">Email</option>
            <option value="telegram">Telegram</option>
          </select>
        </label>
        <label>
          {prefs.channel === "email"
            ? "Email address"
            : "Numeric Telegram chat ID"}
          <input
            type={prefs.channel === "email" ? "email" : "text"}
            pattern={
              prefs.channel === "telegram" ? "-?[1-9][0-9]{0,18}" : undefined
            }
            maxLength={254}
            required={prefs.alerts || prefs.digest}
            value={prefs.destination}
            onChange={(e) =>
              setPrefs({ ...prefs, destination: e.target.value })
            }
          />
        </label>
        <label>
          <input
            type="checkbox"
            checked={prefs.alerts}
            onChange={(e) => setPrefs({ ...prefs, alerts: e.target.checked })}
          />{" "}
          Immediate alerts
        </label>
        <label>
          Alert score (at least)
          <input
            type="number"
            min="0"
            max="100"
            required
            value={prefs.alert_threshold}
            onChange={(e) =>
              setPrefs({ ...prefs, alert_threshold: Number(e.target.value) })
            }
          />
        </label>
        <label>
          <input
            type="checkbox"
            checked={prefs.digest}
            onChange={(e) => setPrefs({ ...prefs, digest: e.target.checked })}
          />{" "}
          Daily digest at 09:00 UTC
        </label>
        <label>
          Digest score (at least)
          <input
            type="number"
            min="0"
            max="100"
            required
            value={prefs.digest_threshold}
            onChange={(e) =>
              setPrefs({ ...prefs, digest_threshold: Number(e.target.value) })
            }
          />
        </label>
        <button disabled={busy}>Save notification settings</button>
        <p role="status">{message}</p>
      </form>
      <h2>Recent deliveries</h2>
      {!history.length ? (
        <p>No delivery attempts yet.</p>
      ) : (
        <ul>
          {history.map((row, i) => (
            <li key={i}>
              {row.title} · {row.kind} via {row.channel}
              <p>
                {new Date(row.attempted_at).toLocaleString()} ·{" "}
                {row.status === "retry"
                  ? "Waiting to retry"
                  : row.status === "uncertain"
                    ? "Delivery uncertain; will not resend"
                    : "Accepted by provider"}
              </p>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
