"use client";
import { Check, ChevronRight } from "lucide-react";
import { PIPELINE_STAGES, PipelineStage } from "@/lib/types";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";

export default function PipelineStepper({ current, onApprove, onReject, onRequestRevision, busy }: {
  current: PipelineStage; onApprove?: () => void; onReject?: () => void; onRequestRevision?: () => void; busy?: boolean;
}) {
  const idx = PIPELINE_STAGES.findIndex((s) => s.stage === current);
  return (
    <div>
      <ol className="flex flex-wrap items-center gap-1">
        {PIPELINE_STAGES.map((s, i) => (
          <li key={s.stage} className="flex items-center gap-1">
            <span title={s.description} className={cn("flex items-center gap-1 rounded-full px-2.5 py-1 text-xs font-medium border",
              i < idx ? "bg-green-100 text-green-800 border-green-200 dark:bg-green-900 dark:text-green-100" :
              i === idx ? "bg-primary text-primary-foreground border-primary" : "bg-muted text-muted-foreground")}>
              {i < idx && <Check className="h-3 w-3" />} {i + 1}. {s.label}
            </span>
            {i < PIPELINE_STAGES.length - 1 && <ChevronRight className="h-3 w-3 text-muted-foreground" />}
          </li>
        ))}
      </ol>
      {current !== PipelineStage.PUBLISHED && (
        <div className="mt-4 flex flex-wrap gap-2">
          <Button size="sm" onClick={onApprove} disabled={busy}>Approve stage</Button>
          <Button size="sm" variant="outline" onClick={onRequestRevision} disabled={busy}>Request revision</Button>
          <Button size="sm" variant="destructive" onClick={onReject} disabled={busy}>Reject</Button>
          <span className="text-xs text-muted-foreground self-center">Current stage: {PIPELINE_STAGES[idx]?.label} — approval moves the project forward.</span>
        </div>
      )}
    </div>
  );
}
