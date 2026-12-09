import { useEffect, useState } from "react";
import { request, type Job } from "../../api";

type Insight = {
  summary: string;
  strengths: string[];
  gaps: string[];
  suggestions: string[];
};
type Match = Job & {
  total: number | null;
  salary_state: string;
  dimensions: Record<string, number | null>;
  disqualified: boolean;
  ai: Insight | null;
  explanation: {
    matched_skills: string[];
    missing_skills: string[];
    matched_roles: string[];
    salary: string;
    location: string;
    required_years: number | null;
    missing_certifications: string[];
    recommendation: string;
    pay: { low: number; high: number; currency: string; period: string } | null;
  };
};

function Evidence({ match }: { match: Match }) {
  const e = match.explanation;
  return (
    <details>
      <summary>Why this score?</summary>
      <dl>
        {Object.entries(match.dimensions).map(([name, n]) => (
          <div key={name}>
            <dt className="inline">{name}: </dt>
            <dd className="inline">
              {n === null ? "Unknown / not scored" : Math.round(n) + "/100"}
            </dd>
          </div>
        ))}
      </dl>
      <p>Matched roles: {e.matched_roles.join(", ") || "None"}</p>
      <p>Matched skills: {e.matched_skills.join(", ") || "None"}</p>
      <p>Skills not found: {e.missing_skills.join(", ") || "None"}</p>
      <p>{e.location}</p>
      <p>
        Salary ({match.salary_state.replace("_", " ")}): {e.salary}
        {e.pay &&
          ` · ${e.pay.low}–${e.pay.high} ${e.pay.currency} (${e.pay.period})`}
      </p>
      <p>
        Required experience:{" "}
        {e.required_years === null ? "Unknown" : `${e.required_years} years`}
      </p>
      {e.missing_certifications.length > 0 && (
        <p>Missing certifications: {e.missing_certifications.join(", ")}</p>
      )}
    </details>
  );
}

function AIInsight({ insight }: { insight: Insight }) {
  return (
    <details>
      <summary>AI insight (optional)</summary>
      <p>{insight.summary}</p>
      <p>Strengths: {insight.strengths.join(", ") || "None"}</p>
      <p>Gaps: {insight.gaps.join(", ") || "None"}</p>
      <p>Suggestions: {insight.suggestions.join(", ") || "None"}</p>
      <p>AI-generated; the rule score and notifications are unchanged.</p>
    </details>
  );
}

export function Matches({ token }: { token: string }) {
  const [rows, setRows] = useState<Match[]>();
  const [error, setError] = useState("");
  useEffect(() => {
    request(token, "/matches")
      .then((r) => r.json())
      .then(setRows)
      .catch((e) => setError(e.message));
  }, [token]);
  if (!rows) return <p>{error || "Loading matches…"}</p>;
  if (!rows.length)
    return (
      <p>Save a profile and follow a board with active jobs to see matches.</p>
    );
  return (
    <ul>
      {rows.map((m) => (
        <li key={m.id}>
          <a
            className="text-blue-700 underline"
            href={m.apply_url}
            target="_blank"
            rel="noreferrer"
          >
            {m.title}
          </a>{" "}
          · {m.company}
          <p>
            {m.disqualified
              ? "Disqualified"
              : m.total === null
                ? "Insufficient evidence"
                : `${m.total}/100`}
          </p>
          <p>{m.explanation.recommendation}</p>
          <Evidence match={m} />
          {m.ai && <AIInsight insight={m.ai} />}
        </li>
      ))}
    </ul>
  );
}
