"use client";

import { useCallback, useState } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import { useDropzone } from "react-dropzone";
import { motion, AnimatePresence } from "framer-motion";
import { Upload, CheckCircle2, XCircle, FileText, Loader2, X } from "lucide-react";
import { api } from "@/lib/api-client";
import { getApiErrorMessage } from "@/lib/api-errors";
import { cn, formatFileSize, getFileTypeIcon } from "@/lib/utils";

const ACCEPTED = {
  "application/pdf": [".pdf"],
  "image/png": [".png"],
  "image/jpeg": [".jpg", ".jpeg"],
  "image/tiff": [".tiff", ".tif"],
  "text/csv": [".csv"],
  "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": [".xlsx"],
  "application/vnd.ms-excel": [".xls"],
};

type UploadStatus = "idle" | "uploading" | "success" | "error";

interface FileItem {
  file: File;
  id: string;
  status: UploadStatus;
  error?: string;
  statementId?: string;
}

export default function UploadPage() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const investigationId = searchParams.get("investigation") || "";
  const [files, setFiles] = useState<FileItem[]>([]);
  const [manualInvId, setManualInvId] = useState(investigationId);

  const onDrop = useCallback((accepted: File[]) => {
    const items: FileItem[] = accepted.map((file) => ({
      file,
      id: `${Date.now()}-${Math.random()}`,
      status: "idle",
    }));
    setFiles((prev) => [...prev, ...items]);
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: ACCEPTED,
    maxSize: 50 * 1024 * 1024,
  });

  const removeFile = (id: string) => {
    setFiles((prev) => prev.filter((f) => f.id !== id));
  };

  const uploadAll = async () => {
    if (!manualInvId.trim()) {
      alert("Please enter an investigation ID or navigate from an investigation page.");
      return;
    }
    for (const item of files.filter((f) => f.status === "idle")) {
      setFiles((prev) =>
        prev.map((f) => (f.id === item.id ? { ...f, status: "uploading" } : f))
      );
      try {
        const res = await api.uploadStatement(manualInvId, item.file);
        setFiles((prev) =>
          prev.map((f) =>
            f.id === item.id ? { ...f, status: "success", statementId: res.data.statement_id } : f
          )
        );
      } catch (err) {
        setFiles((prev) =>
          prev.map((f) =>
            f.id === item.id
              ? { ...f, status: "error", error: getApiErrorMessage(err, "Upload failed") }
              : f
          )
        );
      }
    }
  };

  const allDone = files.length > 0 && files.every((f) => f.status === "success");
  const hasIdle = files.some((f) => f.status === "idle");
  const isUploading = files.some((f) => f.status === "uploading");

  return (
    <div className="p-8 max-w-3xl mx-auto">
      <div className="mb-8">
        <h1 className="text-2xl font-bold tracking-tight">Upload Statement</h1>
        <p className="text-muted-foreground mt-1 text-sm">
          Upload bank statements in PDF, image, CSV, or Excel format for analysis.
        </p>
      </div>

      {/* Investigation ID input */}
      {!investigationId && (
        <div className="glass rounded-xl p-5 mb-6">
          <label className="text-sm font-medium mb-1.5 block">Investigation ID</label>
          <input
            value={manualInvId}
            onChange={(e) => setManualInvId(e.target.value)}
            placeholder="Paste investigation UUID…"
            className="w-full px-3 py-2.5 rounded-lg bg-secondary border border-border text-sm font-mono focus:outline-none focus:ring-2 focus:ring-primary/50 focus:border-primary transition-colors"
          />
          <p className="text-xs text-muted-foreground mt-1.5">
            Or navigate to an investigation and click "Upload statement" from there.
          </p>
        </div>
      )}

      {/* Drop zone */}
      <div
        {...getRootProps()}
        className={cn(
          "glass rounded-xl border-2 border-dashed p-12 text-center cursor-pointer transition-all",
          isDragActive
            ? "border-primary bg-primary/5 scale-[1.01]"
            : "border-border hover:border-primary/50 hover:bg-secondary/30"
        )}
      >
        <input {...getInputProps()} />
        <motion.div
          animate={isDragActive ? { scale: 1.1 } : { scale: 1 }}
          className="flex flex-col items-center gap-3"
        >
          <div className={cn("p-4 rounded-full transition-colors", isDragActive ? "bg-primary/10" : "bg-secondary")}>
            <Upload className={cn("h-8 w-8 transition-colors", isDragActive ? "text-primary" : "text-muted-foreground")} />
          </div>
          <div>
            <p className="font-medium">
              {isDragActive ? "Drop files here…" : "Drag & drop files, or click to browse"}
            </p>
            <p className="text-sm text-muted-foreground mt-1">
              PDF, PNG, JPG, TIFF, CSV, XLSX — max 50 MB per file
            </p>
          </div>
        </motion.div>
      </div>

      {/* File list */}
      <AnimatePresence>
        {files.length > 0 && (
          <motion.div
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            className="glass rounded-xl mt-6 overflow-hidden"
          >
            <div className="px-5 py-3.5 border-b border-border flex items-center justify-between">
              <p className="text-sm font-medium">{files.length} file{files.length !== 1 ? "s" : ""} selected</p>
              {hasIdle && !isUploading && (
                <button
                  onClick={uploadAll}
                  disabled={!manualInvId.trim()}
                  className="px-4 py-1.5 rounded-lg bg-primary text-primary-foreground text-xs font-medium hover:bg-primary/90 disabled:opacity-50 transition-all"
                >
                  Upload all
                </button>
              )}
            </div>
            <div className="divide-y divide-border">
              {files.map((item) => (
                <motion.div
                  key={item.id}
                  initial={{ opacity: 0, x: -8 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0, x: 8 }}
                  className="px-5 py-3.5 flex items-center gap-3"
                >
                  <span className="text-lg">{getFileTypeIcon(item.file.name)}</span>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium truncate">{item.file.name}</p>
                    <p className="text-xs text-muted-foreground">{formatFileSize(item.file.size)}</p>
                    {item.error && <p className="text-xs text-destructive mt-0.5">{item.error}</p>}
                  </div>
                  <div className="flex items-center gap-2 flex-shrink-0">
                    {item.status === "uploading" && (
                      <Loader2 className="h-4 w-4 animate-spin text-primary" />
                    )}
                    {item.status === "success" && (
                      <CheckCircle2 className="h-4 w-4 text-risk-clean" />
                    )}
                    {item.status === "error" && (
                      <XCircle className="h-4 w-4 text-destructive" />
                    )}
                    {item.status === "idle" && (
                      <button
                        onClick={() => removeFile(item.id)}
                        className="p-1 rounded text-muted-foreground hover:text-foreground transition-colors"
                      >
                        <X className="h-3.5 w-3.5" />
                      </button>
                    )}
                  </div>
                </motion.div>
              ))}
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Done state */}
      {allDone && (
        <motion.div
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          className="mt-6 flex gap-3 justify-center"
        >
          <button
            onClick={() => router.push(`/dashboard/investigations/${manualInvId}`)}
            className="px-5 py-2.5 rounded-lg bg-primary text-primary-foreground text-sm font-medium hover:bg-primary/90 transition-all"
          >
            View investigation →
          </button>
          <button
            onClick={() => setFiles([])}
            className="px-5 py-2.5 rounded-lg border border-border text-sm hover:bg-secondary transition-colors"
          >
            Upload more
          </button>
        </motion.div>
      )}
    </div>
  );
}
