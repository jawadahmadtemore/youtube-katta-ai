import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { LucideIcon } from "lucide-react";

export default function StatCard({ title, value, change, icon: Icon }: { title: string; value: string; change?: string; icon: LucideIcon }) {
  return (
    <Card><CardHeader className="flex flex-row items-center justify-between pb-2"><CardTitle className="text-sm font-medium text-muted-foreground">{title}</CardTitle><Icon className="h-4 w-4 text-muted-foreground" /></CardHeader>
      <CardContent><div className="text-2xl font-bold">{value}</div>{change && <p className="text-xs text-muted-foreground mt-1">{change}</p>}</CardContent></Card>
  );
}
