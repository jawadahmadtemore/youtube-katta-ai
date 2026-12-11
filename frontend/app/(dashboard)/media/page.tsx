"use client";
import { useEffect, useRef, useState } from "react";
import { mediaApi, apiErrorMessage } from "@/lib/api";
import { demoMedia } from "@/lib/mock-data";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { formatBytes, formatDuration, formatDate } from "@/lib/utils";
import { Trash2, Upload } from "lucide-react";
import type { MediaAsset } from "@/lib/types";

export default function MediaPage() {
  const [assets, setAssets] = useState<MediaAsset[]>(demoMedia);
  const [filter, setFilter] = useState(""); const [kind, setKind] = useState("");
  const [loading, setLoading] = useState(true); const [demo, setDemo] = useState(false); const [error, setError] = useState("");
  const fileRef = useRef<HTMLInputElement>(null);
  const load = async () => { setLoading(true); try { const { data } = await mediaApi.list(); setAssets(data); setDemo(false); } catch (e) { setDemo(true); setError(apiErrorMessage(e)); } finally { setLoading(false); } };
  useEffect(() => { load(); }, []);
  const upload = async (f: File) => { try { const { data } = await mediaApi.upload(f); setAssets((p) => [data, ...p]); } catch (e) { setError(apiErrorMessage(e)); } };
  const remove = async (id: string) => { try { await mediaApi.remove(id); setAssets((p) => p.filter((a) => a.id !== id)); } catch (e) { setError(apiErrorMessage(e)); } };
  const filtered = assets.filter((a) => (!kind || a.kind === kind) && (!filter || a.name.toLowerCase().includes(filter.toLowerCase())));
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between"><h2 className="text-2xl font-bold">Media Library</h2>
        <Button onClick={() => fileRef.current?.click()}><Upload className="h-4 w-4" /> Upload</Button>
        <input ref={fileRef} type="file" className="hidden" onChange={(e) => { const f = e.target.files?.[0]; if (f) upload(f); }} /></div>
      {demo && <p className="rounded-md border border-amber-300 bg-amber-50 dark:bg-amber-950 px-3 py-2 text-sm">Demo data — API unreachable ({error}).</p>}
      {error && !demo && <p className="text-sm text-red-600">{error}</p>}
      <div className="flex gap-2"><Input placeholder="Search files…" value={filter} onChange={(e) => setFilter(e.target.value)} className="max-w-xs" />
        <select value={kind} onChange={(e) => setKind(e.target.value)} className="h-10 rounded-md border bg-background px-3 text-sm"><option value="">All types</option><option value="video">Video</option><option value="image">Image</option><option value="audio">Audio</option></select></div>
      {loading ? <p className="text-muted-foreground">Loading…</p> : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{filtered.map((a) => (
          <Card key={a.id}><CardContent className="p-4 space-y-2">
            <div className="flex justify-between"><Badge>{a.kind}</Badge><button onClick={() => remove(a.id)} aria-label="Delete" className="text-muted-foreground hover:text-red-600"><Trash2 className="h-4 w-4" /></button></div>
            <p className="font-medium break-all">{a.name}</p>
            <p className="text-xs text-muted-foreground">{formatBytes(a.size_bytes)}{a.duration_sec ? ` · ${formatDuration(a.duration_sec)}` : ""} · {formatDate(a.created_at)}</p>
            <div className="flex flex-wrap gap-1">{a.tags.map((t) => <Badge key={t} variant="outline">{t}</Badge>)}</div>
          </CardContent></Card>
        ))}</div>
      )}
    </div>
  );
}
