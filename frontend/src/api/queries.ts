import { useQuery } from "@tanstack/react-query";
import { apiClient } from "./client";

export const queryKeys = {
  health: ["health"] as const,
  batches: ["batches"] as const,
  batch: (id: number) => ["batches", id] as const,
  batchItems: (id: number) => ["batches", id, "items"] as const,
  settings: ["settings"] as const,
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
