export class ApiError extends Error {
  constructor(public status: number, public data: unknown, message: string) { super(message); }
}

/** Turn a DRF error payload into a readable message. */
export function errorMessage(data: unknown): string {
  if (typeof data === "string") return data;
  if (data && typeof data === "object") {
    const d = data as Record<string, unknown>;
    if (typeof d.detail === "string") return d.detail;
    return Object.entries(d).map(([k, v]) => `${k === "non_field_errors" ? "" : k + ": "}${Array.isArray(v) ? v.join(" ") : String(v)}`).join(" · ");
  }
  return "Une erreur est survenue.";
}

async function parse(res: Response) {
  if (res.status === 204) return null;
  const text = await res.text();
  try { return text ? JSON.parse(text) : null; } catch { return text; }
}

let refreshing: Promise<boolean> | null = null;
async function refresh(): Promise<boolean> {
  refreshing ??= fetch("/api/v1/auth/refresh", { method: "POST", credentials: "include" })
    .then((r) => r.ok).finally(() => { refreshing = null; });
  return refreshing;
}

export async function api<T = unknown>(path: string, init: RequestInit & { json?: unknown } = {}): Promise<T> {
  const { json, headers, ...rest } = init;
  const doFetch = () => fetch(`/api/v1${path}`, {
    credentials: "include", ...rest,
    headers: { ...(json !== undefined ? { "Content-Type": "application/json" } : {}), ...headers },
    body: json !== undefined ? JSON.stringify(json) : rest.body,
  });
  let res = await doFetch();
  if (res.status === 401 && !path.startsWith("/auth/") && (await refresh())) res = await doFetch();
  const data = await parse(res);
  if (!res.ok) {
    if (res.status === 401 && typeof window !== "undefined" && !path.startsWith("/auth/")) window.location.href = "/login";
    throw new ApiError(res.status, data, errorMessage(data));
  }
  return data as T;
}

/** Multipart upload with progress (fetch cannot report upload progress). */
export function uploadFile<T>(path: string, file: File, onProgress: (pct: number) => void): Promise<T> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `/api/v1${path}`);
    xhr.withCredentials = true;
    xhr.upload.onprogress = (e) => e.lengthComputable && onProgress(Math.round((e.loaded / e.total) * 100));
    xhr.onload = () => {
      let data: unknown = null;
      try { data = JSON.parse(xhr.responseText); } catch { /* non-JSON body */ }
      xhr.status >= 200 && xhr.status < 300 ? resolve(data as T) : reject(new ApiError(xhr.status, data, errorMessage(data)));
    };
    xhr.onerror = () => reject(new ApiError(0, null, "Erreur réseau pendant l'envoi."));
    const form = new FormData();
    form.append("file", file);
    xhr.send(form);
  });
}
