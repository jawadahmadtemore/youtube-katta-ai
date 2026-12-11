"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { Eye, Clock, Users, MousePointerClick, Video, DollarSign } from "lucide-react";
import { analyticsApi, projectsApi, approvalsApi, apiErrorMessage } from "@/lib/api";
import { demoAnalytics, demoProjects, demoApprovals } from "@/lib/mock-data";
import StatCard from "@/components/domain/StatCard";
import ProjectCard from "@/components/domain/ProjectCard";
import ApprovalPanel from "@/components/domain/ApprovalPanel";
import { Button } from "@/components/ui/button";
import { formatNumber } from "@/lib/utils";
import type { AnalyticsSummary, Project, Approval } from "@/lib/types";

export default function OverviewPage() {
  const [analytics, setAnalytics] = useState<AnalyticsSummary>(demoAnalytics);
  const [projects, setProjects] = useState<Project[]>(demoProjects);
  const [approvals, setApprovals] = useState<Approval[]>(demoApprovals.filter((a) => a.status === "pending"));
  const [demo, setDemo] = useState(false); const [error, setError] = useState("");
  useEffect(() => {
    (async () => {
      try {
        const [a, p, ap] = await Promise.all([analyticsApi.summary(), projectsApi.list(), approvalsApi.list()]);
        setAnalytics(a.data); setProjects(p.data); setApprovals(ap.data.filter((x) => x.status === "pending"));
      } catch (e) { setDemo(true); setError(apiErrorMessage(e)); }
    })();
  }, []);
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between"><div><h2 className="text-2xl font-bold">Overview</h2><p className="text-muted-foreground text-sm">Your channel at a glance.</p></div><Link href="/studio"><Button>New video</Button></Link></div>
      {demo && <p className="rounded-md border border-amber-300 bg-amber-50 dark:bg-amber-950 px-3 py-2 text-sm">Demo data — API unreachable ({error}). Connect the backend to see live data.</p>}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
        <StatCard title="Views" value={formatNumber(analytics.views)} icon={Eye} change="Last 30 days" />
        <StatCard title="Watch hours" value={formatNumber(analytics.watch_hours)} icon={Clock} />
        <StatCard title="Subscribers" value={formatNumber(analytics.subscribers_gained)} icon={Users} change="gained" />
        <StatCard title="CTR" value={`${analytics.ctr}%`} icon={MousePointerClick} />
        <StatCard title="Videos published" value={String(analytics.videos_published)} icon={Video} />
        <StatCard title="Est. revenue" value={`$${analytics.revenue_estimate.toFixed(2)}`} icon={DollarSign} />
      </div>
      {approvals.length > 0 && (
        <section className="space-y-3"><h3 className="text-lg font-semibold">Waiting for your approval</h3>
          {approvals.map((a) => <ApprovalPanel key={a.id} approval={a} onDecided={(d) => setApprovals((prev) => prev.filter((x) => x.id !== d.id))} />)}
        </section>
      )}
      <section><div className="flex items-center justify-between mb-3"><h3 className="text-lg font-semibold">Recent projects</h3><Link href="/projects" className="text-sm text-primary underline">View all</Link></div>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{projects.slice(0, 6).map((p) => <ProjectCard key={p.id} project={p} />)}</div>
      </section>
    </div>
  );
}
