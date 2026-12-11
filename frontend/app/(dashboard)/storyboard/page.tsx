"use client";
import { useEffect, useState } from "react";
import { storyboardApi, projectsApi, apiErrorMessage } from "@/lib/api";
import { demoScenes, demoProjects } from "@/lib/mock-data";
import { Button } from "@/components/ui/button";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { formatDuration } from "@/lib/utils";
import type { StoryboardScene, Project } from "@/lib/types";

export default function StoryboardPage() {
  const [projects, setProjects] = useState<Project[]>(demoProjects);
  const [projectId, setProjectId] = useState(demoProjects[0]?.id || "");
  const [scenes, setScenes] = useState<StoryboardScene[]>(demoScenes);
  const [loading, setLoading] = useState(false); const [demo, setDemo] = useState(false); const [error, setError] = useState("");
  const load = async (pid: string) => {
    setLoading(true);
    try { const { data } = await storyboardApi.get(pid); setScenes(data); setDemo(false); }
    catch (e) { setScenes(demoScenes); setDemo(true); setError(apiErrorMessage(e)); }
    finally { setLoading(false); }
  };
  useEffect(() => { projectsApi.list().then((r) => { setProjects(r.data); if (r.data[0]) { setProjectId(r.data[0].id); load(r.data[0].id); } }).catch(() => load(projectId)); }, []);
  const generate = async () => { setLoading(true); setError(""); try { const { data } = await storyboardApi.generate(projectId); setScenes(data); } catch (e) { setError(apiErrorMessage(e)); } finally { setLoading(false); } };
  const updateNarration = async (scene: StoryboardScene, narration: string) => {
    setScenes((prev) => prev.map((s) => s.id === scene.id ? { ...s, narration } : s));
    try { await storyboardApi.updateScene(projectId, scene.id, { narration }); } catch (e) { setError(apiErrorMessage(e)); }
  };
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2"><h2 className="text-2xl font-bold">Storyboard</h2><Button onClick={generate} disabled={loading || !projectId}>{loading ? "Generating…" : "Generate storyboard"}</Button></div>
      <Select value={projectId} onChange={(e) => { setProjectId(e.target.value); load(e.target.value); }} className="max-w-sm">{projects.map((p) => <option key={p.id} value={p.id}>{p.title}</option>)}</Select>
      {demo && <p className="rounded-md border border-amber-300 bg-amber-50 dark:bg-amber-950 px-3 py-2 text-sm">Demo data — API unreachable ({error}).</p>}
      {error && !demo && <p className="text-sm text-red-600">{error}</p>}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {scenes.sort((a, b) => a.order - b.order).map((s) => (
          <Card key={s.id}><CardHeader><CardTitle className="text-base">Scene {s.order} — {s.title}</CardTitle><p className="text-xs text-muted-foreground">{formatDuration(s.duration_sec)} · Visual: {s.visual_prompt}</p></CardHeader>
            <CardContent><label className="text-sm font-medium">Narration</label><Textarea value={s.narration} onChange={(e) => updateNarration(s, e.target.value)} rows={3} /></CardContent></Card>
        ))}
      </div>
      {scenes.length === 0 && !loading && <p className="text-muted-foreground">No scenes yet — generate a storyboard.</p>}
    </div>
  );
}
