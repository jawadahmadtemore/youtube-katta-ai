"use client";
import React from "react";
import { useEffect, useState } from "react";
import { projectsApi, apiErrorMessage } from "@/lib/api";
import { demoProjects } from "@/lib/mock-data";
import ProjectCard from "@/components/domain/ProjectCard";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Dialog } from "@/components/ui/dialog";
import { Textarea } from "@/components/ui/textarea";
import type { Project } from "@/lib/types";

export default function ProjectsPage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [search, setSearch] = useState(""); const [status, setStatus] = useState("");
  const [loading, setLoading] = useState(true); const [demo, setDemo] = useState(false); const [error, setError] = useState("");
  const [open, setOpen] = useState(false);
  const [title, setTitle] = useState(""); const [topic, setTopic] = useState(""); const [description, setDescription] = useState("");
  const [saving, setSaving] = useState(false);
  const load = async () => {
    setLoading(true);
    try { const { data } = await projectsApi.list({ search: search || undefined, status: status || undefined }); setProjects(data); setDemo(false); }
    catch (e) { setProjects(demoProjects); setDemo(true); setError(apiErrorMessage(e)); }
    finally { setLoading(false); }
  };
  useEffect(() => { load(); }, []);
  const filtered = projects.filter((p) => (!search || p.title.toLowerCase().includes(search.toLowerCase())) && (!status || p.status === status));
  const create = async (e: React.FormEvent) => {
    e.preventDefault(); setSaving(true); setError("");
    try { const { data } = await projectsApi.create({ title, topic, description }); setProjects((prev) => [data, ...prev]); setOpen(false); setTitle(""); setTopic(""); setDescription(""); }
    catch (err) { setError(apiErrorMessage(err)); } finally { setSaving(false); }
  };
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between"><h2 className="text-2xl font-bold">Projects</h2><Button onClick={() => setOpen(true)}>New project</Button></div>
      {demo && <p className="rounded-md border border-amber-300 bg-amber-50 dark:bg-amber-950 px-3 py-2 text-sm">Demo data — API unreachable ({error}).</p>}
      <div className="flex flex-wrap gap-2">
        <Input placeholder="Search projects…" value={search} onChange={(e) => setSearch(e.target.value)} className="max-w-xs" />
        <Select value={status} onChange={(e) => setStatus(e.target.value)} className="max-w-[180px]">
          <option value="">All statuses</option><option value="draft">Draft</option><option value="in_progress">In progress</option><option value="in_review">In review</option><option value="scheduled">Scheduled</option><option value="published">Published</option>
        </Select>
        <Button variant="outline" onClick={load}>Refresh</Button>
      </div>
      {loading ? <p className="text-muted-foreground">Loading…</p> : filtered.length === 0 ? <p className="text-muted-foreground">No projects found.</p> : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{filtered.map((p) => <ProjectCard key={p.id} project={p} />)}</div>
      )}
      <Dialog open={open} onClose={() => setOpen(false)} title="New project">
        <form onSubmit={create} className="space-y-3">
          <div><label className="text-sm font-medium">Title</label><Input required value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Video title" /></div>
          <div><label className="text-sm font-medium">Topic</label><Input required value={topic} onChange={(e) => setTopic(e.target.value)} placeholder="e.g. AI automation" /></div>
          <div><label className="text-sm font-medium">Description</label><Textarea value={description} onChange={(e) => setDescription(e.target.value)} /></div>
          {error && <p className="text-sm text-red-600">{error}</p>}
          <Button className="w-full" disabled={saving}>{saving ? "Creating…" : "Create project"}</Button>
        </form>
      </Dialog>
    </div>
  );
}
