import React from "react";
import { cn } from "@/lib/utils";
const variants: Record<string, string> = {
  default: "bg-primary text-primary-foreground", secondary: "bg-secondary text-secondary-foreground",
  outline: "border", success: "bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-100",
  warning: "bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-100",
  destructive: "bg-destructive text-destructive-foreground", muted: "bg-muted text-muted-foreground",
};
export function Badge({ className, variant = "default", ...p }: React.HTMLAttributes<HTMLSpanElement> & { variant?: keyof typeof variants }) {
  return <span className={cn("inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold", variants[variant], className)} {...p} />;
}
export default Badge;
