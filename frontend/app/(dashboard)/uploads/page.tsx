"use client";
import { useEffect, useState } from "react";
import { uploadsApi, projectsApi, approvalsApi, apiErrorMessage } from "@/lib/api";
import { demoUploads, demoProjects } from "@/lib/mock-data";
import VideoCard from "@/components/domain/VideoCard";
import UploadProgress from "@/components/domain/UploadProgress";
import { Button } from "@/components/ui/button";
import { Select } from "@/components/ui/select";
import { PipelineStage } from "@/lib/types";
import type { Upload, Project } from "@/lib/types";

export default function UploadsPage() {
  const [uploads, setUploads] = useState<Upload[]>(demoUploads);
  const [projects, setProjects] = useState<Project[]>(demoProjects);
  const [projectId, setProjectId] = useState("");
  const [loading, setLoading] = useState(true); const [demo, setDemo] = useState(false); const [error, setError] = useState(""); const [busy, setBusy] = useState(false);
  const load = async () => { setLoading(true); try { const { data } = await uploadsApi.list(); setUploads(data); const p = await projectsApi.list(); setProjects(p.data); if (p.data[0]) setProjectId(p.data[0].id); setDemo(false); } catch (e) { setDemo(true); setError(apiErrorMessage(e)); } finally { setLoading(false); } };
  useEffect(() => { load(); }, []);
  const uploadDraft = async () => {
    if (!projectId) return; setBusy(true); setError("");
    try {
      // Upload approval is a separate gate from publish approval.
      await approvalsApi.request({ project_id: projectId, stage: PipelineStage.UPLOAD, kind: "upload" });
      const { data } = await uploadsApi.uploadDraft(projectId); setUploads((p) => [data, ...p]);
    } catch (e) { setError(apiErrorMessage(e)); } finally { setBusy(false); }
  };
  const publish = async (id: string) => {
    setBusy(true); setError("");
    try { const { data } = await uploadsApi.publish(id); setUploads((p) => p.map((u) => u.id === id ? data : u)); }
    catch (e) { setError(apiErrorMessage(e) + " — publish requires a separate human approval first."); } finally { setBusy(false); }
  };
  return (
    <div className="space-y-4">
      <h2 className="text-2xl font-bold">Uploads</h2>
      {demo && <p className="rounded-md border border-amber-300 bg-amber-50 dark:bg-amber-950 px-3 py-2 text-sm">Demo data — API unreachable ({error}).</p>}
      <div className="flex flex-wrap gap-2 items-center">
        <Select value={projectId} onChange={(e) => setProjectId(e.target.value)} className="max-w-sm">{projects.map((p) => <option key={p.id} value={p.id}>{p.title}</option>)}</Select>
        <Button onClick={uploadDraft} disabled={busy || !projectId}>{busy ? "Working…" : "Upload as draft (requests upload approval)"}</Button>
      </div>
      {error && <p className="text-sm text-red-600">{error}</p>}
      <p className="text-sm text-muted-foreground">Drafts are private on YouTube. Publishing is a second, separate approval — see Approvals on the project page.</p>
      {loading ? <p className="text-muted-foreground">Loading…</p> : (
        <div className="space-y-3">{uploads.map((u) => (
          <div key={u.id} className="space-y-2"><VideoCard upload={u} />
            <UploadProgress progress={u.progress} status={u.status} label={u.title} />
            {u.status === "draft" && <Button size="sm" onClick={() => publish(u.id)} disabled={busy}>Publish (requires publish approval)</Button>}
          </div>
        ))}</div>
      )}
    </div>
  );
}
