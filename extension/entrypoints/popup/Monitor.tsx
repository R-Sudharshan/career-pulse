import { useEffect, useState } from "react";
import { browser } from "wxt/browser";
import { request, supported, type Board, type Job } from "../../api";

export function Monitor({ token }: { token: string }) {
  const [boards, setBoards] = useState<Board[]>([]);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [url, setUrl] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(true);

  async function reload(change?: () => Promise<unknown>) {
    setBusy(true);
    setError("");
    try {
      if (change) await change();
      const [nextBoards, nextJobs] = await Promise.all([
        request(token, "/sources"),
        request(token, "/jobs"),
      ]);
      setBoards(await nextBoards.json());
      setJobs(await nextJobs.json());
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not load boards.");
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => {
    void reload();
    browser.tabs
      .query({ active: true, currentWindow: true })
      .then(([tab]) => {
        if (tab?.url && supported(tab.url)) setUrl(tab.url);
      })
      .catch(() => setUrl(""));
  }, [token]);

  return (
    <>
      <div className="mt-3 flex gap-2">
        <button
          disabled={!url || busy}
          onClick={() =>
            reload(() => request(token, "/sources", "POST", { url }))
          }
        >
          Add this career page
        </button>
        <button disabled={busy} onClick={() => reload()}>
          Refresh
        </button>
      </div>
      {error && (
        <p role="alert" className="text-red-700">
          {error}
        </p>
      )}
      <h2>Career pages</h2>
      <ul>
        {boards.map((b) => (
          <li key={b.id} className="flex justify-between">
            {b.identifier} · {b.ats}
            <button
              disabled={busy}
              onClick={() =>
                reload(() => request(token, `/sources/${b.id}`, "DELETE"))
              }
            >
              Remove
            </button>
          </li>
        ))}
      </ul>
      <h2>Active jobs</h2>
      {!busy && !jobs.length && !error && (
        <p>No active jobs yet. New boards are checked within a minute.</p>
      )}
      <ul>
        {jobs.map((j) => (
          <li key={j.id}>
            <a
              className="text-blue-700 underline"
              href={j.apply_url}
              target="_blank"
              rel="noreferrer"
            >
              {j.title}
            </a>
            <p>
              {j.company} · {j.location || "Location unspecified"}
            </p>
          </li>
        ))}
      </ul>
    </>
  );
}
