"use client";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { projectsApi, approvalsApi, apiErrorMessage } from "@/lib/api";
import { demoProjects, demoApprovals } from "@/lib/mock-data";
import PipelineStepper from "@/components/domain/PipelineStepper";
import ApprovalPanel from "@/components/domain/ApprovalPanel";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { PIPELINE_STAGES, PipelineStage } from "@/lib/types";
import type { Project, Approval } from "@/lib/types";

export default function ProjectDetailPage() {
  const params = useParams(); const id = String(params.id);
  const [project, setProject] = useState<Project | null>(null);
  const [approvals, setApprovals] = useState<Approval[]>([]);
  const [loading, setLoading] = useState(true); const [demo, setDemo] = useState(false); const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    (async () => {
      try { const { data } = await projectsApi.get(id); setProject(data); const ap = await approvalsApi.list(id); setApprovals(ap.data); }
      catch (e) { setProject(demoProjects.find((p) => p.id === id) || demoProjects[0]); setApprovals(demoApprovals); setDemo(true); setError(apiErrorMessage(e)); }
      finally { setLoading(false); }
    })();
  }, [id]);
  const advance = async (next: PipelineStage) => {
    if (!project) return; setBusy(true);
    try { const { data } = await projectsApi.advance(project.id, next); setProject(data); }
    catch (e) { setError(apiErrorMessage(e)); } finally { setBusy(false); }
  };
  if (loading) return <p className="text-muted-foreground">Loading…</p>;
  if (!project) return <p>Project not found.</p>;
  const idx = PIPELINE_STAGES.findIndex((s) => s.stage === project.stage);
  const next = PIPELINE_STAGES[idx + 1]?.stage;
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div><h2 className="text-2xl font-bold">{project.title}</h2><p className="text-muted-foreground text-sm">{project.topic} · {project.channel_name || "No channel"}</p></div>
        <div className="flex gap-2"><Badge variant="secondary">{project.status}</Badge><Link href="/studio"><Button variant="outline" size="sm">Open in Studio</Button></Link><Link href={`/scripts/${project.id}`}><Button variant="outline" size="sm">Script</Button></Link></div>
      </div>
      {demo && <p className="rounded-md border border-amber-300 bg-amber-50 dark:bg-amber-950 px-3 py-2 text-sm">Demo data — API unreachable ({error}).</p>}
      <PipelineStepper current={project.stage}
        onApprove={next ? () => advance(next) : undefined}
        onReject={() => setError("Stage rejected — add a note in the approval panel below.")}
        onRequestRevision={() => setError("Revision requested — the team has been notified (demo).")}
        busy={busy} />
      {error && <p className="text-sm text-red-600">{error}</p>}
      <section className="space-y-3"><h3 className="text-lg font-semibold">Approvals</h3>
        {approvals.length === 0 ? <p className="text-sm text-muted-foreground">No approvals yet for this project.</p> :
          approvals.map((a) => <ApprovalPanel key={a.id} approval={a} onDecided={(d) => setApprovals((prev) => prev.map((x) => x.id === d.id ? d : x))} />)}
      </section>
      <section className="grid gap-3 sm:grid-cols-3">
        <Link href="/storyboard" className="rounded-lg border p-4 hover:bg-accent">Storyboard →</Link>
        <Link href="/editor" className="rounded-lg border p-4 hover:bg-accent">Video editor →</Link>
        <Link href="/thumbnails" className="rounded-lg border p-4 hover:bg-accent">Thumbnails →</Link>
        <Link href="/seo" className="rounded-lg border p-4 hover:bg-accent">SEO →</Link>
        <Link href="/uploads" className="rounded-lg border p-4 hover:bg-accent">Uploads →</Link>
        <Link href="/calendar" className="rounded-lg border p-4 hover:bg-accent">Schedule →</Link>
      </section>
    </div>
  );
}
