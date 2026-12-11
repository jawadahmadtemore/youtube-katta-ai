"use client";
import { useEffect, useState } from "react";
import { usageApi, apiErrorMessage } from "@/lib/api";
import { demoUsage } from "@/lib/mock-data";
import StatCard from "@/components/domain/StatCard";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { Video, Clock, Coins, Phone } from "lucide-react";
import { formatNumber } from "@/lib/utils";
import type { UsageSummary } from "@/lib/types";

export default function UsagePage() {
  const [usage, setUsage] = useState<UsageSummary>(demoUsage);
  const [demo, setDemo] = useState(false); const [error, setError] = useState("");
  useEffect(() => { usageApi.summary().then((r) => setUsage(r.data)).catch((e) => { setDemo(true); setError(apiErrorMessage(e)); }); }, []);
  const pct = usage.quota ? Math.round((usage.used / usage.quota) * 100) : 0;
  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold">Usage — {usage.period}</h2>
      {demo && <p className="rounded-md border border-amber-300 bg-amber-50 dark:bg-amber-950 px-3 py-2 text-sm">Demo data — API unreachable ({error}).</p>}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard title="Videos generated" value={String(usage.videos_generated)} icon={Video} />
        <StatCard title="Minutes rendered" value={String(usage.minutes_rendered)} icon={Clock} />
        <StatCard title="Tokens used" value={formatNumber(usage.tokens_used)} icon={Coins} />
        <StatCard title="API calls" value={formatNumber(usage.api_calls)} icon={Phone} />
      </div>
      <Card><CardHeader><CardTitle>Plan quota</CardTitle></CardHeader><CardContent className="space-y-2">
        <p className="text-sm">{usage.used} of {usage.quota} credits used ({pct}%)</p><Progress value={pct} />
        <p className="text-xs text-muted-foreground">Quota resets at the start of the next billing period. Upgrade via Settings if you hit the limit.</p>
      </CardContent></Card>
    </div>
  );
}
