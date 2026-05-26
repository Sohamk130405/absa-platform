"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { motion, AnimatePresence } from "framer-motion";
import { Plus, FolderSearch, ArrowUpRight, Trash2, X, Loader2 } from "lucide-react";
import { api } from "@/lib/api-client";
import { getApiErrorMessage } from "@/lib/api-errors";
import { cn, formatDate, timeAgo, scoreToRiskLevel, riskColors, statusColors } from "@/lib/utils";
import type { Investigation } from "@/types";

function CreateModal({
  onClose,
  onCreate,
}: {
  onClose: () => void;
  onCreate: (inv: Investigation) => void;
}) {
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    setLoading(true);
    try {
      const res = await api.createInvestigation({ name: name.trim(), description: description.trim() || undefined });
      onCreate(res.data);
      onClose();
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to create investigation."));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-background/80 backdrop-blur-sm">
      <motion.div
        initial={{ opacity: 0, scale: 0.95 }}
        animate={{ opacity: 1, scale: 1 }}
        exit={{ opacity: 0, scale: 0.95 }}
        className="glass rounded-2xl p-8 w-full max-w-md shadow-2xl"
      >
        <div className="flex items-center justify-between mb-6">
          <h2 className="text-lg font-semibold">New Investigation</h2>
          <button onClick={onClose} className="text-muted-foreground hover:text-foreground transition-colors">
            <X className="h-5 w-5" />
          </button>
        </div>

        {error && (
          <div className="mb-4 p-3 rounded-lg bg-destructive/10 border border-destructive/20 text-sm text-destructive">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="text-sm font-medium mb-1.5 block">Investigation name *</label>
            <input
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. Case #2024-001 — Suspected Layering"
              className="w-full px-3 py-2.5 rounded-lg bg-secondary border border-border text-sm focus:outline-none focus:ring-2 focus:ring-primary/50 focus:border-primary transition-colors"
              autoFocus
            />
          </div>
          <div>
            <label className="text-sm font-medium mb-1.5 block">Description</label>
            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Brief description of the case…"
              rows={3}
              className="w-full px-3 py-2.5 rounded-lg bg-secondary border border-border text-sm focus:outline-none focus:ring-2 focus:ring-primary/50 focus:border-primary transition-colors resize-none"
            />
          </div>
          <div className="flex gap-3 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="flex-1 py-2.5 rounded-lg border border-border text-sm hover:bg-secondary transition-colors"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={loading || !name.trim()}
              className="flex-1 py-2.5 rounded-lg bg-primary text-primary-foreground text-sm font-medium hover:bg-primary/90 disabled:opacity-60 transition-all flex items-center justify-center gap-2"
            >
              {loading && <Loader2 className="h-4 w-4 animate-spin" />}
              {loading ? "Creating…" : "Create"}
            </button>
          </div>
        </form>
      </motion.div>
    </div>
  );
}

export default function InvestigationsPage() {
  const router = useRouter();
  const [investigations, setInvestigations] = useState<Investigation[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);

  useEffect(() => {
    const load = async () => {
      try {
        const res = await api.listInvestigations({ limit: 50 });
        setInvestigations(res.data);
      } finally {
        setIsLoading(false);
      }
    };
    load();
  }, []);

  const handleCreate = (inv: Investigation) => {
    setInvestigations((prev) => [inv, ...prev]);
    router.push(`/dashboard/investigations/${inv.id}`);
  };

  const handleDelete = async (id: string, e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (!confirm("Delete this investigation? This cannot be undone.")) return;
    await api.deleteInvestigation(id);
    setInvestigations((prev) => prev.filter((i) => i.id !== id));
  };

  return (
    <div className="p-8 max-w-7xl mx-auto">
      <AnimatePresence>{showCreate && (
        <CreateModal onClose={() => setShowCreate(false)} onCreate={handleCreate} />
      )}</AnimatePresence>

      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Investigations</h1>
          <p className="text-muted-foreground mt-1 text-sm">
            {investigations.length} case{investigations.length !== 1 ? "s" : ""} total
          </p>
        </div>
        <button
          onClick={() => setShowCreate(true)}
          className="flex items-center gap-2 px-4 py-2.5 rounded-lg bg-primary text-primary-foreground text-sm font-medium hover:bg-primary/90 transition-all"
        >
          <Plus className="h-4 w-4" />
          New investigation
        </button>
      </div>

      {/* Content */}
      {isLoading ? (
        <div className="grid gap-3">
          {[...Array(5)].map((_, i) => (
            <div key={i} className="glass rounded-xl px-6 py-5 animate-pulse flex gap-4">
              <div className="h-4 bg-muted rounded w-1/3" />
              <div className="h-4 bg-muted rounded w-16 ml-auto" />
            </div>
          ))}
        </div>
      ) : investigations.length === 0 ? (
        <div className="glass rounded-xl p-16 text-center">
          <FolderSearch className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
          <h3 className="font-semibold mb-2">No investigations yet</h3>
          <p className="text-muted-foreground text-sm mb-6">
            Create your first investigation to start analyzing bank statements.
          </p>
          <button
            onClick={() => setShowCreate(true)}
            className="px-4 py-2.5 rounded-lg bg-primary text-primary-foreground text-sm font-medium hover:bg-primary/90 transition-all"
          >
            Create investigation
          </button>
        </div>
      ) : (
        <div className="grid gap-3">
          {investigations.map((inv, i) => {
            const level = scoreToRiskLevel(inv.risk_score);
            return (
              <motion.div
                key={inv.id}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0, transition: { delay: i * 0.04 } }}
              >
                <a href={`/dashboard/investigations/${inv.id}`}>
                  <div className="glass rounded-xl px-6 py-4 flex items-center gap-4 hover:border-primary/30 transition-all group cursor-pointer">
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 mb-1">
                        <p className="font-medium truncate group-hover:text-primary transition-colors">
                          {inv.name}
                        </p>
                      </div>
                      {inv.description && (
                        <p className="text-xs text-muted-foreground truncate">{inv.description}</p>
                      )}
                      <p className="text-xs text-muted-foreground mt-1">{timeAgo(inv.created_at)}</p>
                    </div>

                    <div className="flex items-center gap-3 flex-shrink-0">
                      <div className="text-right hidden sm:block">
                        <p className="text-xs text-muted-foreground">Risk score</p>
                        <p className={cn("text-sm font-semibold", `risk-${level}`)}>
                          {inv.risk_score.toFixed(0)}
                        </p>
                      </div>
                      <span className={cn("text-xs px-2.5 py-1 rounded-full font-medium", riskColors[level])}>
                        {level.toUpperCase()}
                      </span>
                      <span className={cn("text-xs px-2.5 py-1 rounded-full", statusColors[inv.status])}>
                        {inv.status}
                      </span>
                      <button
                        onClick={(e) => handleDelete(inv.id, e)}
                        className="p-1.5 rounded-lg text-muted-foreground hover:text-destructive hover:bg-destructive/10 transition-colors opacity-0 group-hover:opacity-100"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                      <ArrowUpRight className="h-4 w-4 text-muted-foreground group-hover:text-primary transition-colors" />
                    </div>
                  </div>
                </a>
              </motion.div>
            );
          })}
        </div>
      )}
    </div>
  );
}
