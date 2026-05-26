import { create } from "zustand";

interface Investigation {
  id: string;
  name: string;
  description?: string;
  status: string;
  risk_score: number;
  summary?: string;
  created_at: string;
  updated_at: string;
}

interface InvestigationState {
  investigations: Investigation[];
  current: Investigation | null;
  isLoading: boolean;
  setInvestigations: (items: Investigation[]) => void;
  setCurrent: (item: Investigation | null) => void;
  setLoading: (v: boolean) => void;
  upsert: (item: Investigation) => void;
  remove: (id: string) => void;
}

export const useInvestigationStore = create<InvestigationState>((set) => ({
  investigations: [],
  current: null,
  isLoading: false,

  setInvestigations: (items) => set({ investigations: items }),
  setCurrent: (item) => set({ current: item }),
  setLoading: (v) => set({ isLoading: v }),

  upsert: (item) =>
    set((state) => {
      const exists = state.investigations.find((i) => i.id === item.id);
      if (exists) {
        return {
          investigations: state.investigations.map((i) => (i.id === item.id ? item : i)),
        };
      }
      return { investigations: [item, ...state.investigations] };
    }),

  remove: (id) =>
    set((state) => ({
      investigations: state.investigations.filter((i) => i.id !== id),
    })),
}));
