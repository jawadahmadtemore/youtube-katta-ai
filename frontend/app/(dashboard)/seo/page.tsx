"use client";
import { useState } from "react";
import { seoApi, apiErrorMessage } from "@/lib/api";
import SeoScore from "@/components/domain/SeoScore";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Select } from "@/components/ui/select";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { demoProjects } from "@/lib/mock-data";
import type { SeoAnalysis } from "@/lib/types";

export default function SeoPage() {
  const [projectId, setProjectId] = useState(demoProjects[0]?.id || "");
  const [title, setTitle] = useState("How AI Automates YouTube in 2026");
  const [description, setDescription] = useState("");
  const [analysis, setAnalysis] = useState<SeoAnalysis | null>(null);
  const [titles, setTitles] = useState<string[]>([]);
  const [loading, setLoading] = useState(false); const [error, setError] = useState("");
  const analyze = async () => { setLoading(true); setError(""); try { const { data } = await seoApi.analyze({ project_id: projectId, title, description }); setAnalysis(data); } catch (e) { setError(apiErrorMessage(e)); } finally { setLoading(false); } };
  const suggest = async () => { setLoading(true); setError(""); try { const { data } = await seoApi.suggestTitles(title); setTitles(data.titles); } catch (e) { setError(apiErrorMessage(e)); } finally { setLoading(false); } };
  return (
    <div className="space-y-4 max-w-4xl">
      <h2 className="text-2xl font-bold">SEO Optimisation</h2>
      <Card><CardHeader><CardTitle>Title & description</CardTitle></CardHeader><CardContent className="space-y-3">
        <div><label className="text-sm font-medium">Project</label><Select value={projectId} onChange={(e) => setProjectId(e.target.value)}>{demoProjects.map((p) => <option key={p.id} value={p.id}>{p.title}</option>)}</Select></div>
        <div><label className="text-sm font-medium">Title</label><Input value={title} onChange={(e) => setTitle(e.target.value)} maxLength={100} /><p className="text-xs text-muted-foreground">{title.length}/100 characters</p></div>
        <div><label className="text-sm font-medium">Description</label><Textarea value={description} onChange={(e) => setDescription(e.target.value)} rows={4} placeholder="Video description with keywords…" /></div>
        {error && <p className="text-sm text-red-600">{error}</p>}
        <div className="flex gap-2"><Button onClick={analyze} disabled={loading}>{loading ? "Analysing…" : "Analyse SEO"}</Button><Button variant="outline" onClick={suggest} disabled={loading}>Suggest titles</Button></div>
      </CardContent></Card>
      {titles.length > 0 && <Card><CardHeader><CardTitle>Suggested titles</CardTitle></CardHeader><CardContent className="space-y-2">{titles.map((t) => <button key={t} onClick={() => setTitle(t)} className="block w-full text-left rounded border p-3 text-sm hover:bg-accent">{t}</button>)}</CardContent></Card>}
      {analysis && <Card><CardHeader><CardTitle>Analysis</CardTitle></CardHeader><CardContent className="space-y-4">
        <SeoScore score={analysis.score} />
        <div><p className="text-sm font-medium">Tags</p><div className="flex flex-wrap gap-1 mt-1">{analysis.tags.map((t) => <Badge key={t} variant="secondary">{t}</Badge>)}</div></div>
        <div><p className="text-sm font-medium">Suggestions</p><ul className="list-disc pl-5 text-sm text-muted-foreground">{analysis.suggestions.map((s) => <li key={s}>{s}</li>)}</ul></div>
      </CardContent></Card>}
    </div>
  );
}
