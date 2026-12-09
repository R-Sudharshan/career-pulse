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
  return checked(response);
}

export async function upload(
  token: string,
  path: string,
  body: FormData,
): Promise<Response> {
  const response = await fetch(`http://127.0.0.1:8000${path}`, {
    method: "POST",
    headers: { Authorization: `Bearer ${token}` },
    body,
    redirect: "error",
  });
  return checked(response);
}

async function checked(response: Response): Promise<Response> {
  if (response.ok) return response;
  if (response.status === 401)
    throw new Error("Token rejected. Sign out and enter a new token.");
  let detail = "";
  try {
    const body = await response.json();
    if (typeof body.detail === "string") detail = `: ${body.detail}`;
  } catch {}
  throw new Error(`Request failed (${response.status})${detail}.`);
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
