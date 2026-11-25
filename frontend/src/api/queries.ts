import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "./client";
import type {
  BatchPullPayload,
  ComposerInspectPayload,
  IntentBuildPayload,
  ItemStatus,
  LikeStatus,
  SettingsPatchPayload,
} from "./types";

export const queryKeys = {
  health: ["health"] as const,
  batches: ["batches"] as const,
  batch: (id: number) => ["batches", id] as const,
  batchItems: (id: number) => ["batches", id, "items"] as const,
  batchReport: (id: number) => ["batches", id, "report"] as const,
  settings: ["settings"] as const,
  composerStatus: ["composer", "status"] as const,
};

export function useHealth() {
  return useQuery({
    queryKey: queryKeys.health,
    queryFn: apiClient.getHealth,
    staleTime: 30_000,
  });
}

export function useBatches() {
  return useQuery({
    queryKey: queryKeys.batches,
    queryFn: apiClient.listBatches,
  });
}

export function useBatchDetail(batchId: number | null) {
  return useQuery({
    queryKey: batchId ? queryKeys.batch(batchId) : ["batches", "none"],
    queryFn: () => apiClient.getBatch(batchId!),
    enabled: batchId !== null,
  });
}

export function useBatchItems(batchId: number | null) {
  return useQuery({
    queryKey: batchId ? queryKeys.batchItems(batchId) : ["batches", "none", "items"],
    queryFn: () => apiClient.getBatchItems(batchId!),
    enabled: batchId !== null,
  });
}

export function useSettings() {
  return useQuery({
    queryKey: queryKeys.settings,
    queryFn: apiClient.getSettings,
  });
}

export function useUpdateItemStatus(batchId: number | null) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      itemId,
      status,
      text,
    }: {
      itemId: number;
      status: ItemStatus;
      text?: string;
    }) => apiClient.updateItemStatus(itemId, status, text),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: queryKeys.batches });
      if (batchId !== null) {
        qc.invalidateQueries({ queryKey: queryKeys.batchItems(batchId) });
        qc.invalidateQueries({ queryKey: queryKeys.batch(batchId) });
      }
      qc.invalidateQueries({ queryKey: queryKeys.health });
    },
  });
}

export function useSyncBatch(batchId: number | null) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (force: boolean = true) => apiClient.syncBatch(batchId!, force),
    onSuccess: () => {
      if (batchId !== null) {
        qc.invalidateQueries({ queryKey: queryKeys.batchItems(batchId) });
      }
    },
  });
}

export function usePullBatch() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: BatchPullPayload = {}) => apiClient.pullBatch(payload),
    onSuccess: (res) => {
      qc.invalidateQueries({ queryKey: queryKeys.batches });
      qc.invalidateQueries({ queryKey: queryKeys.health });
      qc.invalidateQueries({ queryKey: queryKeys.batch(res.batch.id) });
      qc.invalidateQueries({ queryKey: queryKeys.batchItems(res.batch.id) });
    },
  });
}

export function useVerifyBatch(batchId: number | null) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => apiClient.verifyBatch(batchId!),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: queryKeys.batches });
      if (batchId !== null) {
        qc.invalidateQueries({ queryKey: queryKeys.batchItems(batchId) });
        qc.invalidateQueries({ queryKey: queryKeys.batch(batchId) });
      }
    },
  });
}

export function useCheckBrowser() {
  return useMutation({
    mutationFn: apiClient.checkBrowser,
  });
}

export function useExecuteInBrowser() {
  return useMutation({
    mutationFn: ({
      tapLink,
      itemId,
    }: {
      tapLink: string;
      itemId?: number;
    }) => apiClient.executeInBrowser(tapLink, itemId, true),
  });
}

export function useBatchReport(batchId: number | null) {
  return useQuery({
    queryKey: batchId ? queryKeys.batchReport(batchId) : ["batches", "none", "report"],
    queryFn: () => apiClient.getBatchReport(batchId!),
    enabled: batchId !== null,
  });
}

export function useUpdateLikeStatus(batchId: number | null) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ likeId, status }: { likeId: number; status: LikeStatus }) =>
      apiClient.updateLikeStatus(likeId, status),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: queryKeys.batches });
      if (batchId !== null) {
        qc.invalidateQueries({ queryKey: queryKeys.batch(batchId) });
      }
    },
  });
}

export function useUpdateSettings() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (patch: SettingsPatchPayload) => apiClient.updateSettings(patch),
    onSuccess: (updated) => {
      qc.setQueryData(queryKeys.settings, updated);
    },
  });
}

export function useBuildIntent() {
  return useMutation({
    mutationFn: (payload: IntentBuildPayload) => apiClient.buildIntent(payload),
  });
}

export function useComposerStatus() {
  return useQuery({
    queryKey: queryKeys.composerStatus,
    queryFn: apiClient.getComposerStatus,
    staleTime: 60_000,
    retry: false,
  });
}

export function useInspectComposerTarget() {
  return useMutation({
    mutationFn: (payload: ComposerInspectPayload) => apiClient.inspectComposerTarget(payload),
  });
}
