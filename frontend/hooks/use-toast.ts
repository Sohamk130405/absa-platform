import { useState, useEffect, useCallback } from "react";

type ToastType = {
  id: string;
  title?: string;
  description?: string;
  action?: React.ReactNode;
  variant?: "default" | "destructive";
  open?: boolean;
};

let toastCount = 0;
const listeners: Array<(toasts: ToastType[]) => void> = [];
let memoryToasts: ToastType[] = [];

function dispatch(toast: ToastType) {
  memoryToasts = [toast, ...memoryToasts].slice(0, 3);
  listeners.forEach((l) => l(memoryToasts));
}

export function toast(props: Omit<ToastType, "id" | "open">) {
  const id = String(++toastCount);
  dispatch({ ...props, id, open: true });
  setTimeout(() => {
    memoryToasts = memoryToasts.filter((t) => t.id !== id);
    listeners.forEach((l) => l(memoryToasts));
  }, 5000);
}

export function useToast() {
  const [toasts, setToasts] = useState<ToastType[]>(memoryToasts);

  useEffect(() => {
    listeners.push(setToasts);
    return () => {
      const idx = listeners.indexOf(setToasts);
      if (idx > -1) listeners.splice(idx, 1);
    };
  }, []);

  return { toasts, toast };
}
