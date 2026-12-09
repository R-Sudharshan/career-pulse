import { useEffect, useState, type FormEvent } from "react";
import { request } from "../../api";
import type { Profile } from "../../profile";
import { ResumeImport } from "./ResumeImport";
import { Skills } from "./Skills";

const lists = {
  roles: "Target roles",
  locations: "Preferred cities",
  certifications: "Certifications held",
} as const;
const numbers = {
  years: "Years of experience",
  salary_min: "Annual salary minimum",
  salary_preferred: "Preferred annual salary",
} as const;

export function ProfileForm({ token }: { token: string }) {
  const [profile, setProfile] = useState<Profile>();
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    request(token, "/profile")
      .then((r) => r.json())
      .then(setProfile)
      .catch((e) => setMessage(e.message));
  }, [token]);
  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!profile) return;
    const data = new FormData(event.currentTarget);
    const body = { ...profile };
    for (const key of Object.keys(lists) as (keyof typeof lists)[])
      body[key] = String(data.get(key))
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean);
    setBusy(true);
    try {
      await request(token, "/profile", "PUT", body);
      setMessage("Profile saved. Your matches are up to date.");
    } catch (e) {
      setMessage(e instanceof Error ? e.message : "Could not save profile.");
    } finally {
      setBusy(false);
    }
  }
  if (!profile) return <p role="status">{message || "Loading profile…"}</p>;
  return (
    <form className="profile grid gap-3" onSubmit={save}>
      {Object.entries(lists).map(([key, label]) => (
        <label key={key}>
          {label} (comma-separated)
          <input
            key={profile[key as keyof typeof lists].join(", ")}
            name={key}
            defaultValue={profile[key as keyof typeof lists].join(", ")}
          />
        </label>
      ))}
      <label>
        <input
          type="checkbox"
          checked={profile.relocation}
          onChange={(e) =>
            setProfile({ ...profile, relocation: e.target.checked })
          }
        />{" "}
        Willing to relocate
      </label>
      <Skills
        skills={profile.skills}
        change={(skills) => setProfile({ ...profile, skills })}
      />
      <ResumeImport token={token} profile={profile} apply={setProfile} />
      {Object.entries(numbers).map(([key, label]) => (
        <label key={key}>
          {label}
          <input
            type="number"
            min={key === "salary_preferred" ? (profile.salary_min ?? 0) : 0}
            max={key === "years" ? 100 : undefined}
            step={key === "years" ? 1 : "any"}
            value={profile[key as keyof typeof numbers] ?? ""}
            onChange={(e) =>
              setProfile({
                ...profile,
                [key]: e.target.value === "" ? null : Number(e.target.value),
              })
            }
          />
        </label>
      ))}
      <label>
        Salary currency
        <input
          required
          pattern="[A-Z]{3}"
          maxLength={3}
          value={profile.currency}
          onChange={(e) =>
            setProfile({ ...profile, currency: e.target.value.toUpperCase() })
          }
        />
      </label>
      <details>
        <summary>Weights and hard constraints</summary>
        <p>Relative weights, 0–100. Keep at least one positive.</p>
        {Object.entries(profile.weights).map(([key, value]) => (
          <label key={key}>
            {key} weight
            <input
              type="number"
              min="0"
              max="100"
              required
              value={value}
              onChange={(e) =>
                setProfile({
                  ...profile,
                  weights: {
                    ...profile.weights,
                    [key]: Number(e.target.value),
                  },
                })
              }
            />
          </label>
        ))}
        {Object.entries(profile.constraints).map(([key, value]) => (
          <label key={key}>
            <input
              type="checkbox"
              checked={value}
              onChange={(e) =>
                setProfile({
                  ...profile,
                  constraints: {
                    ...profile.constraints,
                    [key]: e.target.checked,
                  },
                })
              }
            />{" "}
            Enforce {key} constraint
          </label>
        ))}
      </details>
      <button disabled={busy}>Save profile</button>
      <p role="status">{message}</p>
    </form>
  );
}
