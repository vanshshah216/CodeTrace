import useSWR, { type SWRConfiguration } from "swr";

export class ApiError extends Error {
  status: number;

  constructor(status: number, text: string) {
    super(text);
    this.status = status;
  }
}

/** Every request to our server goes through here. Errors carry a text that the user can understand. */
export async function api<T = unknown>(method: string, path: string, body?: unknown): Promise<T> {
  const raw = body instanceof Blob;
  let reply: Response;
  try {
    reply = await fetch(`/api${path}`, {
      method,
      headers: raw || body === undefined ? {} : { "content-type": "application/json" },
      body: raw ? body : body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, "No connection to CodeTrace. Please check your internet connection.");
  }
  const text = await reply.text();
  let data: unknown = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    // A proxy in between answered with a page of its own.
  }
  if (!reply.ok) {
    const told = (data as { error?: string } | null)?.error;
    throw new ApiError(reply.status, told ?? "CodeTrace isn't answering right now. Please try again in a moment.");
  }
  return data as T;
}

export function useApi<T>(path: string | null, options?: SWRConfiguration<T, ApiError>) {
  return useSWR<T, ApiError>(path, (address: string) => api<T>("GET", address), {
    shouldRetryOnError: (error) => error.status === 0 || error.status >= 500,
    errorRetryCount: 4,
    ...options,
  });
}

export const message = (error: unknown) => (error instanceof Error ? error.message : "Something went wrong.");
