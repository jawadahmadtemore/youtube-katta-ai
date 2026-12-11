import React from "react";
import { cn } from "@/lib/utils";
export function Table({ className, ...p }: React.TableHTMLAttributes<HTMLTableElement>) { return <div className="w-full overflow-auto rounded-md border"><table className={cn("w-full caption-bottom text-sm", className)} {...p} /></div>; }
export function TableHeader({ className, ...p }: React.HTMLAttributes<HTMLTableSectionElement>) { return <thead className={cn("[&_tr]:border-b", className)} {...p} />; }
export function TableBody({ className, ...p }: React.HTMLAttributes<HTMLTableSectionElement>) { return <tbody className={cn("[&_tr:last-child]:border-0", className)} {...p} />; }
export function TableRow({ className, ...p }: React.HTMLAttributes<HTMLTableRowElement>) { return <tr className={cn("border-b transition-colors hover:bg-muted/50", className)} {...p} />; }
export function TableHead({ className, ...p }: React.ThHTMLAttributes<HTMLTableCellElement>) { return <th className={cn("h-10 px-4 text-left align-middle font-medium text-muted-foreground", className)} {...p} />; }
export function TableCell({ className, ...p }: React.TdHTMLAttributes<HTMLTableCellElement>) { return <td className={cn("p-4 align-middle", className)} {...p} />; }
export default Table;
