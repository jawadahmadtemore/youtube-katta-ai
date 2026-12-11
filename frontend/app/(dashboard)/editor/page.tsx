"use client";
import { useState } from "react";
import { renderApi, voiceApi, apiErrorMessage } from "@/lib/api";
import { demoProjects, demoScenes } from "@/lib/mock-data";
import { Button } from "@/components/ui/button";
import { Select } from "@/components/ui/select";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { Play, Pause, Scissors, Volume2, Type } from "lucide-react";

const TRACKS = [
  { id: "v1", label: "Video — main", color: "bg-blue-500" },
  { id: "a1", label: "Audio — voiceover", color: "bg-green-500" },
  { id: "a2", label: "Audio — music", color: "bg-purple-500" },
  { id: "t1", label: "Text / captions", color: "bg-amber-500" },
];

export default function EditorPage() {
  const [projectId, setProjectId] = useState(demoProjects[0]?.id || "");
  const [playing, setPlaying] = useState(false); const [playhead, setPlayhead] = useState(24);
  const [renderProgress, setRenderProgress] = useState<number | null>(null);
  const [renderStatus, setRenderStatus] = useState(""); const [error, setError] = useState(""); const [busy, setBusy] = useState(false);
  const render = async () => {
    setBusy(true); setError(""); setRenderProgress(0); setRenderStatus("Queued");
    try {
      const { data } = await renderApi.start(projectId);
      setRenderStatus(data.status);
      const poll = async () => {
        const { data: s } = await renderApi.status(data.job_id);
        setRenderProgress(s.progress); setRenderStatus(s.status);
        if (s.status !== "done" && s.status !== "failed" && s.progress < 100) setTimeout(poll, 2000);
      };
      poll();
    } catch (e) { setError(apiErrorMessage(e)); setRenderStatus("Failed — see error"); } finally { setBusy(false); }
  };
  const generateVoice = async () => {
    setBusy(true); setError("");
    try { const { data } = await voiceApi.generate({ project_id: projectId, script_id: projectId, voice: "en-US-AriaNeural" }); setRenderStatus(`Voiceover ready (${data.duration_sec}s)`); }
    catch (e) { setError(apiErrorMessage(e)); } finally { setBusy(false); }
  };
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2"><h2 className="text-2xl font-bold">Video Editor</h2>
        <div className="flex gap-2"><Select value={projectId} onChange={(e) => setProjectId(e.target.value)} className="w-64">{demoProjects.map((p) => <option key={p.id} value={p.id}>{p.title}</option>)}</Select>
        <Button variant="outline" onClick={generateVoice} disabled={busy}><Volume2 className="h-4 w-4" /> Generate voiceover</Button>
        <Button onClick={render} disabled={busy}>{busy ? "Rendering…" : "Render video"}</Button></div></div>
      {error && <p className="text-sm text-red-600">{error}</p>}
      <Card><CardContent className="p-4">
        <div className="aspect-video rounded bg-black flex items-center justify-center text-white relative">
          <button onClick={() => setPlaying(!playing)} aria-label={playing ? "Pause" : "Play"} className="rounded-full bg-white/20 p-4">{playing ? <Pause /> : <Play />}</button>
          <span className="absolute bottom-2 right-3 text-xs">Preview — {demoProjects.find((p) => p.id === projectId)?.title}</span>
        </div>
        <div className="mt-3 flex items-center gap-2"><Button variant="ghost" size="icon" aria-label="Cut"><Scissors className="h-4 w-4" /></Button><Button variant="ghost" size="icon" aria-label="Captions"><Type className="h-4 w-4" /></Button>
          <input type="range" min={0} max={100} value={playhead} onChange={(e) => setPlayhead(Number(e.target.value))} className="flex-1" aria-label="Playhead" /><span className="text-sm tabular-nums">{playhead}%</span></div>
      </CardContent></Card>
      <Card><CardHeader><CardTitle>Timeline</CardTitle></CardHeader><CardContent className="space-y-3">
        {TRACKS.map((t) => (
          <div key={t.id} className="flex items-center gap-3"><span className="w-40 text-xs text-muted-foreground truncate">{t.label}</span>
            <div className="flex-1 h-8 rounded bg-muted relative overflow-hidden">
              {demoScenes.map((s, i) => <div key={s.id} className={`absolute top-0 h-full ${t.color} opacity-70 border-r border-white`} style={{ left: `${i * 30}%`, width: "28%" }} title={s.title} />)}
            </div></div>
        ))}
        <p className="text-xs text-muted-foreground">Clips are placed from the storyboard scenes. Drag-and-drop editing is a planned enhancement; use the render action to produce the video.</p>
      </CardContent></Card>
      {renderProgress !== null && <Card><CardContent className="p-4 space-y-2"><p className="text-sm">Render: {renderStatus}</p><Progress value={renderProgress} /></CardContent></Card>}
    </div>
  );
}
