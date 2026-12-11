"use client";
import { useEffect, useState } from "react";
import { thumbnailsApi, projectsApi, apiErrorMessage } from "@/lib/api";
import { demoThumbnails, demoProjects } from "@/lib/mock-data";
import { Button } from "@/components/ui/button";
import { Select } from "@/components/ui/select";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Image as ImageIcon, Check } from "lucide-react";
import type { Thumbnail, Project } from "@/lib/types";

export default function ThumbnailsPage() {
  const [projects, setProjects] = useState<Project[]>(demoProjects);
  const [projectId, setProjectId] = useState(demoProjects[0]?.id || "");
  const [thumbs, setThumbs] = useState<Thumbnail[]>(demoThumbnails);
  const [loading, setLoading] = useState(false); const [demo, setDemo] = useState(false); const [error, setError] = useState("");
  const load = async (pid: string) => { setLoading(true); try { const { data } = await thumbnailsApi.list(pid); setThumbs(data); setDemo(false); } catch (e) { setDemo(true); setError(apiErrorMessage(e)); } finally { setLoading(false); } };
  useEffect(() => { projectsApi.list().then((r) => { setProjects(r.data); if (r.data[0]) { setProjectId(r.data[0].id); load(r.data[0].id); } }).catch(() => load(projectId)); }, []);
  const generate = async () => { setLoading(true); setError(""); try { const title = projects.find((p) => p.id === projectId)?.title || ""; const { data } = await thumbnailsApi.generate({ project_id: projectId, title }); setThumbs(data); } catch (e) { setError(apiErrorMessage(e)); } finally { setLoading(false); } };
  const select = async (id: string) => { try { await thumbnailsApi.select(id); setThumbs((p) => p.map((t) => ({ ...t, selected: t.id === id }))); } catch (e) { setError(apiErrorMessage(e)); } };
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2"><h2 className="text-2xl font-bold">Thumbnails</h2><Button onClick={generate} disabled={loading}>{loading ? "Generating…" : "Generate 3 variants"}</Button></div>
      <Select value={projectId} onChange={(e) => { setProjectId(e.target.value); load(e.target.value); }} className="max-w-sm">{projects.map((p) => <option key={p.id} value={p.id}>{p.title}</option>)}</Select>
      {demo && <p className="rounded-md border border-amber-300 bg-amber-50 dark:bg-amber-950 px-3 py-2 text-sm">Demo data — API unreachable ({error}).</p>}
      {error && !demo && <p className="text-sm text-red-600">{error}</p>}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{thumbs.map((t) => (
        <Card key={t.id} className={t.selected ? "ring-2 ring-primary" : ""}><CardContent className="p-4 space-y-3">
          <div className="aspect-video rounded bg-muted flex items-center justify-center">{t.image_url ? <img src={t.image_url} alt="Thumbnail variant" className="h-full w-full object-cover rounded" /> : <ImageIcon className="h-8 w-8 text-muted-foreground" />}</div>
          <div className="flex items-center gap-2"><Badge variant="secondary">Score {t.score}/100</Badge><Badge variant="outline">Est. CTR {t.ctr_estimate}%</Badge>{t.selected && <Badge variant="success"><Check className="h-3 w-3" /> Selected</Badge>}</div>
          {!t.selected && <Button variant="outline" size="sm" onClick={() => select(t.id)}>Select this thumbnail</Button>}
        </CardContent></Card>
      ))}</div>
    </div>
  );
}
