import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { browser } from "wxt/browser";
import { Monitor } from "./Monitor";
import "./style.css";

function Popup() {
  const [token, setToken] = useState("");
  const [input, setInput] = useState("");
  useEffect(() => {
    browser.storage.local
      .get("token")
      .then((v) => setToken(String(v.token || "")));
  }, []);
  async function save(value: string) {
    if (value) await browser.storage.local.set({ token: value });
    else await browser.storage.local.remove("token");
    setToken(value);
    setInput("");
  }
  return (
    <>
      <header className="flex items-center justify-between">
        <h1 className="text-lg font-bold">CareerPulse</h1>
        {token && <button onClick={() => save("")}>Sign out</button>}
      </header>
      {token ? (
        <Monitor token={token} />
      ) : (
        <form
          className="mt-4 flex gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            void save(input.trim());
          }}
        >
          <input
            className="rounded border p-1"
            aria-label="Account token"
            type="password"
            placeholder="Account token"
            value={input}
            onChange={(e) => setInput(e.target.value)}
          />
          <button disabled={!input.trim()}>Connect</button>
        </form>
      )}
    </>
  );
}
createRoot(document.getElementById("root")!).render(<Popup />);
