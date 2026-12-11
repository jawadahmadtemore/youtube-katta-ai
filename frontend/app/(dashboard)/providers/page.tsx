"use client";
import { useEffect, useState } from "react";
import { providersApi, apiErrorMessage } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Select } from "@/components/ui/select";
import type { Provider } from "@/lib/types";

const FALLBACK: Provider[] = [
  { id: "p-openai", name: "OpenAI", kind: "llm", model: "gpt-4o", enabled: true, api_key_configured: false },
  { id: "p-anthropic", name: "Anthropic", kind: "llm", model: "claude-3-5-sonnet", enabled: false, api_key_configured: false },
  { id: "p-elevenlabs", name: "ElevenLabs", kind: "tts", model: "eleven_multilingual_v2", enabled: true, api_key_configured: false },
  { id: "p-stability", name: "Stability AI", kind: "image", model: "sd3-large", enabled: false, api_key_configured: false },
];

export default function ProvidersPage() {
  const [providers, setProviders] = useState<Provider[]>(FALLBACK);
  const [demo, setDemo] = useState(false); const [error, setError] = useState(""); const [busy, setBusy] = useState("");
  const [testResult, setTestResult] = useState<Record<string, string>>({});
  useEffect(() => { providersApi.list().then((r) => setProviders(r.data)).catch((e) => { setDemo(true); setError(apiErrorMessage(e)); }); }, []);
  const toggle = async (p: Provider) => { setBusy(p.id); try { const { data } = await providersApi.update(p.id, { enabled: !p.enabled }); setProviders((prev) => prev.map((x) => x.id === p.id ? data : x)); } catch (e) { setError(apiErrorMessage(e)); } finally { setBusy(""); } };
  const changeModel = async (p: Provider, model: string) => { setBusy(p.id); try { const { data } = await providersApi.update(p.id, { model }); setProviders((prev) => prev.map((x) => x.id === p.id ? data : x)); } catch (e) { setError(apiErrorMessage(e)); } finally { setBusy(""); } };
  const test = async (p: Provider) => { setBusy(p.id); try { const { data } = await providersApi.test(p.id); setTestResult((prev) => ({ ...prev, [p.id]: data.ok ? `OK — ${data.latency_ms}ms` : "Failed" })); } catch (e) { setTestResult((prev) => ({ ...prev, [p.id]: apiErrorMessage(e) })); } finally { setBusy(""); } };
  return (
    <div className="space-y-4">
      <h2 className="text-2xl font-bold">AI Providers</h2>
      {demo && <p className="rounded-md border border-amber-300 bg-amber-50 dark:bg-amber-950 px-3 py-2 text-sm">Demo data — API unreachable ({error}). Provider keys are stored server-side, never in this UI.</p>}
      {error && !demo && <p className="text-sm text-red-600">{error}</p>}
      <div className="grid gap-4 sm:grid-cols-2">{providers.map((p) => (
        <Card key={p.id}><CardHeader><CardTitle className="text-base flex items-center gap-2">{p.name} <Badge variant="secondary">{p.kind}</Badge> <Badge variant={p.enabled ? "success" : "muted"}>{p.enabled ? "Enabled" : "Disabled"}</Badge></CardTitle></CardHeader>
          <CardContent className="space-y-3">
            <div><label className="text-sm font-medium">Model</label><Select value={p.model} onChange={(e) => changeModel(p, e.target.value)} disabled={busy === p.id}>
              <option value={p.model}>{p.model}</option><option value="gpt-4o">gpt-4o</option><option value="gpt-4o-mini">gpt-4o-mini</option><option value="claude-3-5-sonnet">claude-3-5-sonnet</option><option value="gemini-1.5-pro">gemini-1.5-pro</option></Select></div>
            <p className="text-xs text-muted-foreground">API key: {p.api_key_configured ? "configured" : "not configured — set it in the backend environment"}</p>
            <div className="flex gap-2"><Button variant="outline" size="sm" onClick={() => toggle(p)} disabled={busy === p.id}>{p.enabled ? "Disable" : "Enable"}</Button>
              <Button variant="outline" size="sm" onClick={() => test(p)} disabled={busy === p.id}>Test connection</Button></div>
            {testResult[p.id] && <p className="text-sm">{testResult[p.id]}</p>}
          </CardContent></Card>
      ))}</div>
    </div>
  );
}
