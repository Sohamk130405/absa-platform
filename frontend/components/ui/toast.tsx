"use client";

import * as React from "react";
import { cn } from "@/lib/utils";

export const ToastProvider = ({ children }: { children: React.ReactNode }) => <>{children}</>;

export const ToastViewport = () => (
  <div className="fixed top-4 right-4 z-[100] flex flex-col gap-2 w-80 pointer-events-none" />
);

interface ToastProps {
  children: React.ReactNode;
  variant?: "default" | "destructive";
  open?: boolean;
}

export const Toast = ({ children, variant, open }: ToastProps) => {
  if (!open) return null;
  return (
    <div
      className={cn(
        "pointer-events-auto relative flex w-full items-center justify-between gap-2 overflow-hidden rounded-lg border p-4 shadow-lg glass text-sm",
        variant === "destructive"
          ? "border-destructive/20 text-destructive"
          : "border-border text-foreground"
      )}
    >
      {children}
    </div>
  );
};

export const ToastTitle = ({ children }: { children: React.ReactNode }) => (
  <p className="font-semibold text-sm">{children}</p>
);

export const ToastDescription = ({ children }: { children: React.ReactNode }) => (
  <p className="text-xs text-muted-foreground">{children}</p>
);

export const ToastClose = () => (
  <button className="absolute right-2 top-2 text-muted-foreground hover:text-foreground text-xs">✕</button>
);
