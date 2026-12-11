"use client";
import { useEffect, useState } from "react";
import { analyticsApi, apiErrorMessage } from "@/lib/api";
import { demoAnalytics } from "@/lib/mock-data";
import StatCard from "@/components/domain/StatCard";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Select } from "@/components/ui/select";
import { Eye, Clock, Users, MousePointerClick, Video, DollarSign } from "lucide-react";
import { formatNumber } from "@/lib/utils";
import type { AnalyticsSummary } from "@/lib/types";

export default function AnalyticsPage() {
  const [summary, setSummary] = useState<AnalyticsSummary>(demoAnalytics);
  const [series, setSeries] = useState<{ date: string; views: number; subscribers: number }[]>([]);
  const [days, setDays] = useState(30); const [demo, setDemo] = useState(false); const [error, setError] = useState("");
  useEffect(() => {
    (async () => {
      try { const { data } = await analyticsApi.summary({ days }); setSummary(data); const s = await analyticsApi.timeseries(days); setSeries(s.data); }
      catch (e) { setDemo(true); setError(apiErrorMessage(e)); setSeries(Array.from({ length: 7 }, (_, i) => ({ date: `2026-12-0${i + 1}`, views: 3000 + i * 400, subscribers: 40 + i * 5 }))); }
    })();
  }, [days]);
  const max = Math.max(1, ...series.map((s) => s.views));
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between"><h2 className="text-2xl font-bold">Analytics</h2>
        <Select value={String(days)} onChange={(e) => setDays(Number(e.target.value))} className="w-40"><option value="7">Last 7 days</option><option value="30">Last 30 days</option><option value="90">Last 90 days</option></Select></div>
      {demo && <p className="rounded-md border border-amber-300 bg-amber-50 dark:bg-amber-950 px-3 py-2 text-sm">Demo data — API unreachable ({error}).</p>}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
        <StatCard title="Views" value={formatNumber(summary.views)} icon={Eye} />
        <StatCard title="Watch hours" value={formatNumber(summary.watch_hours)} icon={Clock} />
        <StatCard title="Subscribers gained" value={formatNumber(summary.subscribers_gained)} icon={Users} />
        <StatCard title="CTR" value={`${summary.ctr}%`} icon={MousePointerClick} />
        <StatCard title="Videos published" value={String(summary.videos_published)} icon={Video} />
        <StatCard title="Est. revenue" value={`$${summary.revenue_estimate.toFixed(2)}`} icon={DollarSign} />
      </div>
      <Card><CardHeader><CardTitle>Views over time</CardTitle></CardHeader><CardContent>
        <div className="flex items-end gap-1 h-40">{series.map((s) => (
          <div key={s.date} className="flex-1 flex flex-col items-center gap-1" title={`${s.date}: ${s.views} views`}>
            <div className="w-full bg-primary rounded-t" style={{ height: `${(s.views / max) * 140}px` }} />
            <span className="text-[10px] text-muted-foreground">{s.date.slice(5)}</span>
          </div>
        ))}</div>
      </CardContent></Card>
    </div>
  );
}
