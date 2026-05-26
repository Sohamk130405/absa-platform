import { useCallback, useState } from "react";
import { api } from "@/lib/api-client";
import { getApiErrorMessage } from "@/lib/api-errors";

export type UploadStatus = "idle" | "uploading" | "success" | "error";

export interface UploadItem {
  id: string;
  file: File;
  status: UploadStatus;
  progress: number;
  error?: string;
  statementId?: string;
}

export function useUpload(investigationId: string) {
  const [items, setItems] = useState<UploadItem[]>([]);
  const [isUploading, setIsUploading] = useState(false);

  const addFiles = useCallback((files: File[]) => {
    const newItems: UploadItem[] = files.map((file) => ({
      id: `${Date.now()}-${Math.random().toString(36).slice(2)}`,
      file,
      status: "idle",
      progress: 0,
    }));
    setItems((prev) => [...prev, ...newItems]);
  }, []);

  const removeItem = useCallback((id: string) => {
    setItems((prev) => prev.filter((i) => i.id !== id));
  }, []);

  const clearAll = useCallback(() => setItems([]), []);

  const updateItem = (id: string, patch: Partial<UploadItem>) => {
    setItems((prev) => prev.map((i) => (i.id === id ? { ...i, ...patch } : i)));
  };

  const uploadAll = useCallback(async () => {
    const pending = items.filter((i) => i.status === "idle");
    if (!pending.length || !investigationId) return;

    setIsUploading(true);

    for (const item of pending) {
      updateItem(item.id, { status: "uploading", progress: 10 });

      try {
        const res = await api.uploadStatement(investigationId, item.file);
        updateItem(item.id, {
          status: "success",
          progress: 100,
          statementId: res.data.statement_id,
        });
      } catch (err) {
        updateItem(item.id, {
          status: "error",
          progress: 0,
          error: getApiErrorMessage(err, "Upload failed. Please retry."),
        });
      }
    }

    setIsUploading(false);
  }, [items, investigationId]);

  const retryItem = useCallback(
    async (id: string) => {
      const item = items.find((i) => i.id === id);
      if (!item || !investigationId) return;

      updateItem(id, { status: "uploading", progress: 10, error: undefined });
      try {
        const res = await api.uploadStatement(investigationId, item.file);
        updateItem(id, { status: "success", progress: 100, statementId: res.data.statement_id });
      } catch (err) {
        updateItem(id, {
          status: "error",
          progress: 0,
          error: getApiErrorMessage(err, "Upload failed. Please retry."),
        });
      }
    },
    [items, investigationId]
  );

  return {
    items,
    isUploading,
    hasIdle: items.some((i) => i.status === "idle"),
    allDone: items.length > 0 && items.every((i) => i.status === "success"),
    addFiles,
    removeItem,
    clearAll,
    uploadAll,
    retryItem,
  };
}
