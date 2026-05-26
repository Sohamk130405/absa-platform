import { useCallback, useEffect, useState } from "react";
import { api } from "@/lib/api-client";
import { getApiErrorMessage } from "@/lib/api-errors";
import type { Investigation } from "@/types";

export function useInvestigation(id: string) {
  const [investigation, setInvestigation] = useState<Investigation | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!id) return;
    setIsLoading(true);
    try {
      const res = await api.getInvestigation(id);
      setInvestigation(res.data);
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to load investigation"));
    } finally {
      setIsLoading(false);
    }
  }, [id]);

  useEffect(() => { load(); }, [load]);

  return { investigation, isLoading, error, reload: load };
}

export function useInvestigations() {
  const [investigations, setInvestigations] = useState<Investigation[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  const load = useCallback(async () => {
    setIsLoading(true);
    try {
      const res = await api.listInvestigations({ limit: 50 });
      setInvestigations(res.data);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const create = async (name: string, description?: string) => {
    const res = await api.createInvestigation({ name, description });
    setInvestigations((prev) => [res.data, ...prev]);
    return res.data as Investigation;
  };

  const remove = async (id: string) => {
    await api.deleteInvestigation(id);
    setInvestigations((prev) => prev.filter((i) => i.id !== id));
  };

  return { investigations, isLoading, create, remove, reload: load };
}
