export type Board = { id: number; identifier: string; ats: string };
export type Job = {
  id: number;
  title: string;
  company: string;
  location: string;
  apply_url: string;
};

export async function request(
  token: string,
  path: string,
  method = "GET",
  body?: object,
): Promise<Response> {
  const response = await fetch(`http://127.0.0.1:8000${path}`, {
    method,
    headers: {
      Authorization: `Bearer ${token}`,
      ...(body && { "Content-Type": "application/json" }),
    },
    body: body ? JSON.stringify(body) : undefined,
    redirect: "error",
  });
  if (!response.ok)
    throw new Error(
      response.status === 401
        ? "Token rejected. Sign out and enter a new token."
        : `Request failed (${response.status}).`,
    );
  return response;
}

export function supported(url: string | undefined): boolean {
  if (!url) return false;
  const parts = new URL(url);
  return (
    ["https:", "http:"].includes(parts.protocol) &&
    [
      "jobs.lever.co",
      "boards.greenhouse.io",
      "job-boards.greenhouse.io",
    ].includes(parts.hostname) &&
    /^\/[a-z\d_-]+(?:\/|$)/i.test(parts.pathname)
  );
}
