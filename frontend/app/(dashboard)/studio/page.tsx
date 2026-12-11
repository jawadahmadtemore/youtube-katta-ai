"use client";
import React from "react";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { researchApi, scriptsApi, providersApi, projectsApi, apiErrorMessage, mediaApi } from "@/lib/api";
import { demoProjects } from "@/lib/mock-data";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Select } from "@/components/ui/select";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Tabs } from "@/components/ui/tabs";
import { isValidUrl } from "@/lib/utils";
import type { Project, Provider } from "@/lib/types";

const PROVIDERS = [
  { provider: "openai", models: ["gpt-4o", "gpt-4o-mini"] },
  { provider: "anthropic", models: ["claude-3-5-sonnet", "claude-3-haiku"] },
  { provider: "google", models: ["gemini-1.5-pro", "gemini-1.5-flash"] },
];

export default function StudioPage() {
  const router = useRouter();
  const [tab, setTab] = useState("topic");
  const [topic, setTopic] = useState(""); const [prompt, setPrompt] = useState("");
  const [url, setUrl] = useState(""); const [file, setFile] = useState<File | null>(null);
  const [provider, setProvider] = useState("openai"); const [model, setModel] = useState("gpt-4o");
  const [tone, setTone] = useState("educational"); const [length, setLength] = useState("medium");
  const [projects, setProjects] = useState<Project[]>(demoProjects); const [projectId, setProjectId] = useState("");
  const [providers, setProviders] = useState<Provider[]>([]);
  const [loading, setLoading] = useState(false); const [error, setError] = useState("");
  const [result, setResult] = useState("");
  useEffect(() => {
    projectsApi.list().then((r) => { setProjects(r.data); if (r.data[0]) setProjectId(r.data[0].id); }).catch(() => { if (demoProjects[0]) setProjectId(demoProjects[0].id); });
    providersApi.list().then((r) => setProviders(r.data)).catch(() => undefined);
  }, []);
  const models = PROVIDERS.find((p) => p.provider === provider)?.models || [];
  const generate = async (e: React.FormEvent) => {
    e.preventDefault(); setError(""); setResult("");
    if (tab === "website" || tab === "article" || tab === "youtube") {
      if (!isValidUrl(url)) { setError("Enter a valid http(s) URL."); return; }
    }
    if (!projectId) { setError("Select a project first."); return; }
    setLoading(true);
    try {
      if (tab !== "topic") {
        const kind = tab === "youtube" ? "youtube" : tab === "article" ? "article" : "website";
        const { data } = await researchApi.generateFromUrl({ url, kind });
        setResult(`Title: ${data.title}\n\nOutline:\n${data.outline.map((o, i) => `${i + 1}. ${o}`).join("\n")}`);
      }
      if (file) await mediaApi.upload(file, projectId);
      const { data } = await scriptsApi.generate({ project_id: projectId, prompt: prompt || topic, provider, model, tone, length });
      setResult((prev) => (prev ? prev + "\n\n--- Script ---\n" : "") + data.content);
      router.refresh();
    } catch (err) { setError(apiErrorMessage(err)); } finally { setLoading(false); }
  };
  return (
    <div className="space-y-6 max-w-4xl">
      <div><h2 className="text-2xl font-bold">AI Content Studio</h2><p className="text-muted-foreground text-sm">Start from a topic, a prompt, a URL, or a file. The AI drafts; you approve.</p></div>
      <Card><CardHeader><CardTitle>Generate a script</CardTitle><CardDescription>Pick a source, a provider and a model.</CardDescription></CardHeader>
        <CardContent>
          <form onSubmit={generate} className="space-y-4">
            <Tabs tabs={[{ id: "topic", label: "Topic / Prompt" }, { id: "website", label: "Website URL" }, { id: "article", label: "Article URL" }, { id: "youtube", label: "YouTube URL" }, { id: "file", label: "File upload" }]} active={tab} onChange={setTab} />
            {tab === "topic" && (<>
              <div><label className="text-sm font-medium">Topic</label><Input value={topic} onChange={(e) => setTopic(e.target.value)} placeholder="e.g. How AI automates YouTube" required /></div>
              <div><label className="text-sm font-medium">Prompt / brief</label><Textarea value={prompt} onChange={(e) => setPrompt(e.target.value)} placeholder="Audience, angle, key points…" rows={4} /></div>
            </>)}
            {tab !== "topic" && tab !== "file" && (
              <div><label className="text-sm font-medium">{tab === "youtube" ? "Reference YouTube URL" : tab === "article" ? "Article URL" : "Website URL"}</label>
                <Input value={url} onChange={(e) => setUrl(e.target.value)} placeholder="https://…" required /></div>
            )}
            {tab === "file" && (
              <div><label className="text-sm font-medium">Reference file (PDF, text, doc)</label><Input type="file" accept=".pdf,.txt,.md,.docx" onChange={(e) => setFile(e.target.files?.[0] || null)} /><p className="text-xs text-muted-foreground mt-1">{file ? file.name : "Optional — uploaded to the media library and used as research context."}</p></div>
            )}
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              <div><label className="text-sm font-medium">Project</label><Select value={projectId} onChange={(e) => setProjectId(e.target.value)}>{projects.map((p) => <option key={p.id} value={p.id}>{p.title}</option>)}</Select></div>
              <div><label className="text-sm font-medium">Provider</label><Select value={provider} onChange={(e) => { setProvider(e.target.value); const m = PROVIDERS.find((x) => x.provider === e.target.value)?.models[0]; if (m) setModel(m); }}>
                {PROVIDERS.map((p) => <option key={p.provider} value={p.provider}>{p.provider}</option>)}</Select>
                {providers.length > 0 && <p className="text-xs text-muted-foreground mt-1">{providers.filter((p) => p.enabled).length} provider(s) enabled in settings.</p>}</div>
              <div><label className="text-sm font-medium">Model</label><Select value={model} onChange={(e) => setModel(e.target.value)}>{models.map((m) => <option key={m} value={m}>{m}</option>)}</Select></div>
              <div><label className="text-sm font-medium">Tone</label><Select value={tone} onChange={(e) => setTone(e.target.value)}><option value="educational">Educational</option><option value="entertaining">Entertaining</option><option value="professional">Professional</option><option value="casual">Casual</option></Select></div>
              <div><label className="text-sm font-medium">Length</label><Select value={length} onChange={(e) => setLength(e.target.value)}><option value="short">Short (~3 min)</option><option value="medium">Medium (~8 min)</option><option value="long">Long (~15 min)</option></Select></div>
            </div>
            {error && <p className="text-sm text-red-600">{error}</p>}
            <Button disabled={loading}>{loading ? "Generating…" : "Generate script"}</Button>
          </form>
        </CardContent></Card>
      {result && <Card><CardHeader><CardTitle>Result</CardTitle></CardHeader><CardContent><pre className="whitespace-pre-wrap text-sm">{result}</pre><Button variant="outline" className="mt-4" onClick={() => router.push("/scripts")}>Open in Scripts</Button></CardContent></Card>}
    </div>
  );
}
