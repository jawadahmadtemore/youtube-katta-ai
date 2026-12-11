"use client";
import { Progress } from "@/components/ui/progress";
export default function UploadProgress({ progress, status, label }: { progress: number; status: string; label?: string }) {
  return (
    <div className="space-y-2">
      <div className="flex justify-between text-sm"><span>{label || "Upload"}</span><span className="text-muted-foreground">{status} · {Math.round(progress)}%</span></div>
      <Progress value={progress} />
    </div>
  );
}
