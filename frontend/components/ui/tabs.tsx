"use client";
import React from "react";
import { cn } from "@/lib/utils";
export function Tabs({ tabs, active, onChange }: { tabs: { id: string; label: string }[]; active: string; onChange: (id: string) => void }) {
  return (
    <div className="flex gap-1 rounded-md bg-muted p-1 w-fit max-w-full overflow-x-auto" role="tablist">
      {tabs.map((t) => (
        <button key={t.id} role="tab" aria-selected={active === t.id} onClick={() => onChange(t.id)}
          className={cn("rounded px-3 py-1.5 text-sm font-medium whitespace-nowrap", active === t.id ? "bg-background shadow text-foreground" : "text-muted-foreground hover:text-foreground")}>
          {t.label}
        </button>
      ))}
    </div>
  );
}
export default Tabs;
