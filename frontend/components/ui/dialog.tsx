"use client";
import React from "react";
import { X } from "lucide-react";
import { cn } from "@/lib/utils";
export function Dialog({ open, onClose, title, children, className }: { open: boolean; onClose: () => void; title?: string; children: React.ReactNode; className?: string }) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4" role="dialog" aria-modal="true">
      <div className="absolute inset-0 bg-black/50" onClick={onClose} />
      <div className={cn("relative w-full max-w-lg rounded-lg border bg-card p-6 shadow-lg", className)}>
        <div className="flex items-center justify-between mb-4">
          {title ? <h2 className="text-lg font-semibold">{title}</h2> : <span />}
          <button onClick={onClose} aria-label="Close" className="rounded p-1 hover:bg-accent"><X className="h-4 w-4" /></button>
        </div>
        {children}
      </div>
    </div>
  );
}
export default Dialog;
