import { useCallback, useEffect, useState } from "react";
import { api } from "@/lib/api-client";
import { getApiErrorMessage } from "@/lib/api-errors";
import type { GraphData } from "@/types";

export function useGraphData(investigationId: string) {
  const [graphData, setGraphData] = useState<GraphData | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!investigationId) return;
    setIsLoading(true);
    setError(null);
    try {
      const res = await api.getGraph(investigationId);
      setGraphData(res.data);
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to load graph"));
    } finally {
      setIsLoading(false);
    }
  }, [investigationId]);

  useEffect(() => { load(); }, [load]);

  return { graphData, isLoading, error, reload: load };
}
