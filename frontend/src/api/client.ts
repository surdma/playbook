import type {
  AppSettings,
  BatchDetail,
  BatchItemsResponse,
  BatchPullPayload,
  BatchPullResponse,
  BatchReportResponse,
  BatchSummary,
  BatchSyncResponse,
  BatchVerifyResponse,
  BrowserCheckResponse,
  BrowserExecuteResponse,
  ComposerInspectPayload,
  ComposerInspectResponse,
  ComposerStatusResponse,
  HealthResponse,
  IntentBuildPayload,
  IntentBuildResponse,
  ItemStatus,
  ItemStatusUpdateResponse,
  LikeStatus,
  LikeStatusUpdateResponse,
  SettingsPatchPayload,
} from "./types";

const API_ORIGIN = (import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/+$/, "");
export const API_BASE = `${API_ORIGIN}/api/v1`;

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
  updateItemStatus: (itemId: number, status: ItemStatus, text?: string) =>
    request<ItemStatusUpdateResponse>(`/items/${itemId}/status`, {
      method: "POST",
      body: JSON.stringify({ status, ...(text !== undefined ? { text } : {}) }),
    }),
  syncBatch: (batchId: number, force = true) =>
    request<BatchSyncResponse>(`/batches/${batchId}/sync`, {
      method: "POST",
      body: JSON.stringify({ force }),
    }),
  pullBatch: (payload: BatchPullPayload = {}) =>
    request<BatchPullResponse>("/batches/pull", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  verifyBatch: (batchId: number) =>
    request<BatchVerifyResponse>(`/batches/${batchId}/verify`, {
      method: "POST",
    }),
  checkBrowser: () =>
    request<BrowserCheckResponse>("/browser/check", {
      method: "POST",
    }),
  executeInBrowser: (tapLink: string, itemId?: number, openInNewTab = true) =>
    request<BrowserExecuteResponse>("/browser/execute", {
      method: "POST",
      body: JSON.stringify({
        tap_link: tapLink,
        open_in_new_tab: openInNewTab,
        ...(itemId !== undefined ? { item_id: itemId } : {}),
      }),
    }),
  updateLikeStatus: (likeId: number, status: LikeStatus) =>
    request<LikeStatusUpdateResponse>(`/likes/${likeId}/status`, {
      method: "POST",
      body: JSON.stringify({ status }),
    }),
  getBatchReport: (batchId: number) =>
    request<BatchReportResponse>(`/batches/${batchId}/report`),
  updateSettings: (patch: SettingsPatchPayload) =>
    request<AppSettings>("/settings", {
      method: "PUT",
      body: JSON.stringify(patch),
    }),
  buildIntent: (payload: IntentBuildPayload) =>
    request<IntentBuildResponse>("/intent/build", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getComposerStatus: () => request<ComposerStatusResponse>("/composer/status"),
  inspectComposerTarget: (payload: ComposerInspectPayload) =>
    request<ComposerInspectResponse>("/composer/inspect", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
};
