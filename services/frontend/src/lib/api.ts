// Shared helper for every call to registry-service, weather-service, planner-service and agent-service.
// Only server code calls these; the browser never does.

export type Result<T> =
  | { ok: true; data: T }
  | { ok: false; status: number; message: string };

export function requireEnv(name: string): string {
  const value = process.env[name];
  if (!value) {
    throw new Error(`Missing environment variable ${name}. See .env.example.`);
  }
  return value;
}

async function readResult<T>(service: string, response: Response): Promise<Result<T>> {
  if (!response.ok) {
    let message = `${service} returned status ${response.status}`;
    try {
      const problem = await response.json();
      if (typeof problem?.detail === "string") message = problem.detail;
    } catch {
      // Body was not JSON; keep the generic message.
    }
    return { ok: false, status: response.status, message };
  }
  return { ok: true, data: (await response.json()) as T };
}

export async function getJson<T>(service: string, url: string): Promise<Result<T>> {
  try {
    const response = await fetch(url, {
      cache: "no-store",
      signal: AbortSignal.timeout(3000),
    });
    return await readResult<T>(service, response);
  } catch {
    return { ok: false, status: 503, message: `${service} is unavailable` };
  }
}

export async function postJson<T>(service: string, url: string, body: unknown): Promise<Result<T>> {
  try {
    const response = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      cache: "no-store",
      // An LLM turn can take a while; the 3 s limit used for reads would cut it off.
      signal: AbortSignal.timeout(90000),
    });
    return await readResult<T>(service, response);
  } catch {
    return { ok: false, status: 503, message: `${service} is unavailable` };
  }
}
