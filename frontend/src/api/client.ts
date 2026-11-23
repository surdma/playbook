import type {
  AppSettings,
  BatchDetail,
  BatchItemsResponse,
  BatchSummary,
  HealthResponse,
} from "./types";

const API_BASE = "/api/v1";

export class ApiError extends Error {
  status: number;
  code: string;

  constructor(status: number, code: string, message: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    ...init,
  });

  if (!res.ok) {
    let code = "http_error";
    let message = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body?.error?.message) {
        message = body.error.message;
        code = body.error.code ?? code;
      } else if (body?.detail) {
        message = String(body.detail);
      }
    } catch {
      // ignore non-JSON error body
    }
    throw new ApiError(res.status, code, message);
  }

  return res.json() as Promise<T>;
}

export const apiClient = {
  getHealth: () => request<HealthResponse>("/health"),
  listBatches: () => request<BatchSummary[]>("/batches"),
  getBatch: (batchId: number) => request<BatchDetail>(`/batches/${batchId}`),
  getBatchItems: (batchId: number) =>
    request<BatchItemsResponse>(`/batches/${batchId}/items`),
  getSettings: () => request<AppSettings>("/settings"),
};
