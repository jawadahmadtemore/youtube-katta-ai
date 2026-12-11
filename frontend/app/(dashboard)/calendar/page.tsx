"use client";
import React from "react";
import { useEffect, useState } from "react";
import { schedulingApi, projectsApi, apiErrorMessage } from "@/lib/api";
import { demoSchedule, demoProjects } from "@/lib/mock-data";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { formatDateTime } from "@/lib/utils";
import type { ScheduledVideo, Project } from "@/lib/types";

export default function CalendarPage() {
  const [items, setItems] = useState<ScheduledVideo[]>(demoSchedule);
  const [projects, setProjects] = useState<Project[]>(demoProjects);
  const [projectId, setProjectId] = useState(""); const [when, setWhen] = useState("");
  const [loading, setLoading] = useState(true); const [demo, setDemo] = useState(false); const [error, setError] = useState(""); const [busy, setBusy] = useState(false);
  const load = async () => { setLoading(true); try { const { data } = await schedulingApi.list(); setItems(data); const p = await projectsApi.list(); setProjects(p.data); if (p.data[0]) setProjectId(p.data[0].id); setDemo(false); } catch (e) { setDemo(true); setError(apiErrorMessage(e)); } finally { setLoading(false); } };
  useEffect(() => { load(); }, []);
  const schedule = async (e: React.FormEvent) => {
    e.preventDefault(); if (!projectId || !when) { setError("Pick a project and a date/time."); return; }
    setBusy(true); setError("");
    try { const { data } = await schedulingApi.schedule({ project_id: projectId, scheduled_at: new Date(when).toISOString() }); setItems((p) => [...p, data].sort((a, b) => a.scheduled_at.localeCompare(b.scheduled_at))); }
    catch (err) { setError(apiErrorMessage(err)); } finally { setBusy(false); }
  };
  const cancel = async (id: string) => { try { await schedulingApi.cancel(id); setItems((p) => p.filter((x) => x.id !== id)); } catch (e) { setError(apiErrorMessage(e)); } };
  const sorted = [...items].sort((a, b) => a.scheduled_at.localeCompare(b.scheduled_at));
  return (
    <div className="space-y-4">
      <h2 className="text-2xl font-bold">Publishing Calendar</h2>
      {demo && <p className="rounded-md border border-amber-300 bg-amber-50 dark:bg-amber-950 px-3 py-2 text-sm">Demo data — API unreachable ({error}).</p>}
      <form onSubmit={schedule} className="flex flex-wrap gap-2 items-end">
        <div><label className="text-sm font-medium">Project</label><Select value={projectId} onChange={(e) => setProjectId(e.target.value)} className="w-64">{projects.map((p) => <option key={p.id} value={p.id}>{p.title}</option>)}</Select></div>
        <div><label className="text-sm font-medium">Publish at</label><Input type="datetime-local" value={when} onChange={(e) => setWhen(e.target.value)} /></div>
        <Button disabled={busy}>{busy ? "Scheduling…" : "Schedule"}</Button>
      </form>
      {error && <p className="text-sm text-red-600">{error}</p>}
      {loading ? <p className="text-muted-foreground">Loading…</p> : (
        <div className="space-y-3">{sorted.map((s) => (
          <Card key={s.id}><CardContent className="p-4 flex flex-wrap items-center gap-3">
            <div className="flex-1 min-w-0"><p className="font-medium">{s.title}</p><p className="text-sm text-muted-foreground">{s.channel_name} · {formatDateTime(s.scheduled_at)}</p></div>
            <Badge variant="secondary">{s.status}</Badge>
            <Button variant="outline" size="sm" onClick={() => cancel(s.id)}>Cancel</Button>
          </CardContent></Card>
        ))}
        {sorted.length === 0 && <p className="text-muted-foreground">Nothing scheduled yet.</p>}</div>
      )}
    </div>
  );
}
