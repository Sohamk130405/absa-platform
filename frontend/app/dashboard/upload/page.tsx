"use client";

import { useCallback, useState } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import { useDropzone } from "react-dropzone";
import { motion, AnimatePresence } from "framer-motion";
import { Upload, CheckCircle2, XCircle, FileText, Loader2, X } from "lucide-react";
import { api } from "@/lib/api-client";
import { getApiErrorMessage } from "@/lib/api-errors";
import { cn, formatFileSize, getFileTypeIcon } from "@/lib/utils";
import { useUploadStatus } from "@/hooks/useUploadStatus";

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
  taskId?: string;
}

// Progress stepper steps mapping
const STEP_NAMES: Record<string, string> = {
  uploaded: "Uploaded",
  detecting_format: "Detecting format",
  parsing: "Parsing",
  normalising: "Normalizing",
  enriching: "Enriching",
  fraud_detection: "Fraud detection",
  ml_analysis: "ML analysis",
  storing_file: "Storing file",
  complete: "Complete",
};

interface ProcessingStepperProps {
  currentStep?: string;
  isComplete: boolean;
  isFailed: boolean;
  error?: string;
}

function ProcessingStepper({
  currentStep,
  isComplete,
  isFailed,
  error,
}: ProcessingStepperProps) {
  const steps = [
    "uploaded",
    "detecting_format",
    "parsing",
    "normalising",
    "enriching",
    "fraud_detection",
    "ml_analysis",
    "storing_file",
    "complete",
  ];

  const currentIdx = steps.indexOf(currentStep || "uploaded");

  return (
    <div className="space-y-4">
      <div className="space-y-2">
        {steps.map((step, idx) => {
          const isActive = idx === currentIdx;
          const isPassed = idx < currentIdx;
          const isCurrent = idx === currentIdx && !isComplete;

          return (
            <div key={step} className="flex items-center gap-3">
              <div
                className={cn(
                  "w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold transition-all",
                  isPassed ? "bg-risk-clean text-white" : isActive || isCurrent ? "bg-primary text-white" : "bg-secondary text-muted-foreground"
                )}
              >
                {isPassed ? "✓" : idx + 1}
              </div>
              <span
                className={cn(
                  "text-sm transition-colors",
                  isPassed || isActive ? "text-foreground font-medium" : "text-muted-foreground"
                )}
              >
                {STEP_NAMES[step] || step}
              </span>
              {isCurrent && <Loader2 className="h-4 w-4 ml-auto animate-spin text-primary" />}
            </div>
          );
        })}
      </div>

      {isComplete && (
        <motion.div
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          className="p-4 rounded-lg bg-risk-clean/10 border border-risk-clean/30 text-risk-clean text-sm"
        >
          ✓ Analysis complete! You can now view the investigation.
        </motion.div>
      )}

      {isFailed && (
        <motion.div
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          className="p-4 rounded-lg bg-destructive/10 border border-destructive/30 text-destructive text-sm"
        >
          <strong>Error:</strong> {error || "Processing failed. Please try again."}
        </motion.div>
      )}
    </div>
  );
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
            f.id === item.id
              ? {
                  ...f,
                  status: "success",
                  statementId: res.data.statement_id,
                  taskId: res.data.task_id,
                }
              : f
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

  const allDone = files.length > 0 && files.every((f) => f.status !== "uploading");
  const hasIdle = files.some((f) => f.status === "idle");
  const isUploading = files.some((f) => f.status === "uploading");

  // Get first successfully uploaded file for tracking
  const firstSuccessfulFile = files.find((f) => f.taskId);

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
                <FileItemRow
                  key={item.id}
                  item={item}
                  onRemove={() => removeFile(item.id)}
                />
              ))}
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Processing stepper - show when file is being processed */}
      {firstSuccessfulFile && firstSuccessfulFile.taskId && (
        <ProcessingProgress
          taskId={firstSuccessfulFile.taskId}
          statementId={firstSuccessfulFile.statementId}
          investigationId={manualInvId}
        />
      )}

      {/* Done state */}
      {allDone && !firstSuccessfulFile?.taskId && files.some((f) => f.status === "success") && (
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

interface FileItemRowProps {
  item: FileItem;
  onRemove: () => void;
}

function FileItemRow({ item, onRemove }: FileItemRowProps) {
  return (
    <motion.div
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
            onClick={onRemove}
            className="p-1 rounded text-muted-foreground hover:text-foreground transition-colors"
          >
            <X className="h-3.5 w-3.5" />
          </button>
        )}
      </div>
    </motion.div>
  );
}

interface ProcessingProgressProps {
  taskId: string;
  statementId?: string;
  investigationId: string;
}

function ProcessingProgress({
  taskId,
  statementId,
  investigationId,
}: ProcessingProgressProps) {
  const router = useRouter();
  const { state, step, isComplete, isFailed, error } = useUploadStatus(taskId);

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      className="glass rounded-xl p-6 mt-6"
    >
      <h3 className="text-lg font-semibold mb-4">Processing statement…</h3>
      <ProcessingStepper
        currentStep={step}
        isComplete={isComplete}
        isFailed={isFailed}
        error={error}
      />

      {/* Action buttons */}
      <div className="flex gap-3 mt-6">
        {isComplete && (
          <button
            onClick={() => router.push(`/dashboard/investigations/${investigationId}`)}
            className="px-5 py-2.5 rounded-lg bg-primary text-primary-foreground text-sm font-medium hover:bg-primary/90 transition-all flex-1"
          >
            View investigation →
          </button>
        )}
        {isFailed && (
          <button
            onClick={() => window.location.reload()}
            className="px-5 py-2.5 rounded-lg border border-border text-sm hover:bg-secondary transition-colors flex-1"
          >
            Retry
          </button>
        )}
      </div>
    </motion.div>
  );
}
