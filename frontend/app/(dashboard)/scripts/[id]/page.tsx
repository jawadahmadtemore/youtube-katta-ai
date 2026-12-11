"use client";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { scriptsApi, approvalsApi, apiErrorMessage } from "@/lib/api";
import { demoScript } from "@/lib/mock-data";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { wordCount } from "@/lib/utils";
import type { Script } from "@/lib/types";

export default function ScriptEditorPage() {
  const params = useParams(); const id = String(params.id);
  const [script, setScript] = useState<Script | null>(null);
  const [content, setContent] = useState(""); const [note, setNote] = useState("");
  const [loading, setLoading] = useState(true); const [saving, setSaving] = useState(false);
  const [demo, setDemo] = useState(false); const [error, setError] = useState(""); const [saved, setSaved] = useState("");
  useEffect(() => {
    (async () => {
      try { const { data } = await scriptsApi.get(id); setScript(data); setContent(data.content); }
      catch (e) { setScript(demoScript); setContent(demoScript.content); setDemo(true); setError(apiErrorMessage(e)); }
      finally { setLoading(false); }
    })();
  }, [id]);
  const save = async () => {
    if (!script) return; setSaving(true); setSaved(""); setError("");
    try { const { data } = await scriptsApi.update(script.id, { content, note: note || undefined }); setScript(data); setSaved("Saved as a new version."); }
    catch (e) { setError(apiErrorMessage(e)); } finally { setSaving(false); }
  };
  const restore = async (version: number) => {
    if (!script) return; setSaving(true);
    try { const { data } = await scriptsApi.restoreVersion(script.id, version); setScript(data); setContent(data.content); setSaved(`Restored version ${version}.`); }
    catch (e) { setError(apiErrorMessage(e)); } finally { setSaving(false); }
  };
  const requestApproval = async () => {
    if (!script) return; setSaving(true);
    try { await approvalsApi.request({ project_id: script.project_id, stage: "SCRIPT" as never, kind: "script", note: "Script ready for review" }); setSaved("Approval requested."); }
    catch (e) { setError(apiErrorMessage(e)); } finally { setSaving(false); }
  };
  if (loading) return <p className="text-muted-foreground">Loading…</p>;
  if (!script) return <p>Script not found.</p>;
  return (
    <div className="grid gap-6 lg:grid-cols-3">
      <div className="lg:col-span-2 space-y-4">
        <div className="flex items-center justify-between"><h2 className="text-2xl font-bold">{script.title}</h2><Badge variant={script.status === "approved" ? "success" : "warning"}>{script.status}</Badge></div>
        {demo && <p className="rounded-md border border-amber-300 bg-amber-50 dark:bg-amber-950 px-3 py-2 text-sm">Demo data — API unreachable ({error}).</p>}
        <Textarea value={content} onChange={(e) => setContent(e.target.value)} rows={20} className="font-mono text-sm" />
        <p className="text-sm text-muted-foreground">{wordCount(content)} words · ~{Math.ceil(wordCount(content) / 150)} min spoken</p>
        <div><label className="text-sm font-medium">Version note</label><Input value={note} onChange={(e) => setNote(e.target.value)} placeholder="What changed in this version?" /></div>
        <div className="flex flex-wrap gap-2">
          <Button onClick={save} disabled={saving}>{saving ? "Saving…" : "Save new version"}</Button>
          <Button variant="outline" onClick={requestApproval} disabled={saving}>Request approval</Button>
        </div>
        {saved && <p className="text-sm text-green-600">{saved}</p>}{error && !demo && <p className="text-sm text-red-600">{error}</p>}
      </div>
      <aside className="space-y-4">
        <Card><CardHeader><CardTitle>Version history</CardTitle></CardHeader><CardContent className="space-y-3">
          {script.versions.map((v) => (
            <div key={v.id} className="rounded border p-3 text-sm">
              <div className="flex justify-between"><span className="font-medium">v{v.version}</span><span className="text-muted-foreground">{v.created_at.slice(0, 10)}</span></div>
              <p className="text-muted-foreground">{v.author}{v.note ? ` — ${v.note}` : ""}</p>
              <Button variant="outline" size="sm" className="mt-2" onClick={() => restore(v.version)} disabled={saving}>Restore</Button>
            </div>
          ))}
          {script.versions.length === 0 && <p className="text-sm text-muted-foreground">No versions yet.</p>}
        </CardContent></Card>
      </aside>
    </div>
  );
}
