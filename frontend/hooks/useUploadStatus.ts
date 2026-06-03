import { useEffect, useState } from "react";
import { apiClient } from "@/lib/api-client";

export interface UploadStatusData {
  task_id: string;
  state: "PENDING" | "PROGRESS" | "SUCCESS" | "FAILURE";
  step?: string;
  statement_id?: string;
  error?: string;
}

export interface UseUploadStatusReturn {
  state: string;
  step?: string;
  isComplete: boolean;
  isFailed: boolean;
  error?: string;
  isLoading: boolean;
}

/**
 * Hook to poll upload/processing status from backend.
 *
 * Polls every 3000ms until task completes or fails.
 * Automatically cleans up interval on unmount.
 *
 * @param taskId Celery task ID from upload response
 * @returns Object with state, step, completion flags, and error if any
 */
export function useUploadStatus(taskId: string): UseUploadStatusReturn {
  const [data, setData] = useState<UploadStatusData | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | undefined>();

  useEffect(() => {
    if (!taskId) {
      setIsLoading(false);
      return;
    }

    let intervalId: NodeJS.Timeout;
    let isMounted = true;

    const poll = async () => {
      try {
        const response = await apiClient.get<UploadStatusData>(`/upload/${taskId}/status`);
        if (isMounted) {
          setData(response.data);
          setError(undefined);
          setIsLoading(false);

          // Stop polling if task is complete or failed
          if (response.data.state === "SUCCESS" || response.data.state === "FAILURE") {
            if (intervalId) clearInterval(intervalId);
          }
        }
      } catch (err) {
        if (isMounted) {
          setError(
            err instanceof Error ? err.message : "Failed to fetch upload status"
          );
          setIsLoading(false);
        }
      }
    };

    // Poll immediately, then every 3 seconds
    poll();
    intervalId = setInterval(poll, 3000);

    return () => {
      isMounted = false;
      if (intervalId) clearInterval(intervalId);
    };
  }, [taskId]);

  const isComplete = data?.state === "SUCCESS";
  const isFailed = data?.state === "FAILURE";

  return {
    state: data?.state || "PENDING",
    step: data?.step,
    isComplete,
    isFailed,
    error: error || data?.error,
    isLoading,
  };
}
