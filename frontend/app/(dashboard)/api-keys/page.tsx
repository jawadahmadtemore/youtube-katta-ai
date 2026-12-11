"use client";
import React from "react";
import { useEffect, useState } from "react";
import { apiKeysApi, apiErrorMessage } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Dialog } from "@/components/ui/dialog";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { formatDate } from "@/lib/utils";
import type { ApiKey } from "@/lib/types";

export default function ApiKeysPage() {
  const [keys, setKeys] = useState<ApiKey[]>([]);
  const [loading, setLoading] = useState(true); const [error, setError] = useState("");
  const [open, setOpen] = useState(false); const [name, setName] = useState(""); const [newKey, setNewKey] = useState(""); const [saving, setSaving] = useState(false);
  const load = async () => { setLoading(true); try { const { data } = await apiKeysApi.list(); setKeys(data); } catch (e) { setError(apiErrorMessage(e)); } finally { setLoading(false); } };
  useEffect(() => { load(); }, []);
  const create = async (e: React.FormEvent) => {
    e.preventDefault(); setSaving(true); setError("");
    try { const { data } = await apiKeysApi.create(name); setNewKey(data.key); setKeys((p) => [...p, data]); setName(""); }
    catch (err) { setError(apiErrorMessage(err)); } finally { setSaving(false); }
  };
  const revoke = async (id: string) => { try { await apiKeysApi.revoke(id); setKeys((p) => p.filter((k) => k.id !== id)); } catch (e) { setError(apiErrorMessage(e)); } };
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between"><h2 className="text-2xl font-bold">API Keys</h2><Button onClick={() => setOpen(true)}>Create key</Button></div>
      <p className="text-sm text-muted-foreground">Keys for programmatic access to this platform. A new key is shown once — copy it now.</p>
      {error && <p className="text-sm text-red-600">{error}</p>}
      {newKey && <div className="rounded-md border border-amber-300 bg-amber-50 dark:bg-amber-950 p-3 text-sm break-all"><strong>New key (shown once):</strong> {newKey}</div>}
      {loading ? <p className="text-muted-foreground">Loading…</p> : (
        <Table><TableHeader><TableRow><TableHead>Name</TableHead><TableHead>Prefix</TableHead><TableHead>Created</TableHead><TableHead>Last used</TableHead><TableHead /></TableRow></TableHeader>
          <TableBody>{keys.map((k) => <TableRow key={k.id}><TableCell>{k.name}</TableCell><TableCell className="font-mono">{k.prefix}…</TableCell><TableCell>{formatDate(k.created_at)}</TableCell><TableCell>{k.last_used_at ? formatDate(k.last_used_at) : "Never"}</TableCell><TableCell><Button variant="destructive" size="sm" onClick={() => revoke(k.id)}>Revoke</Button></TableCell></TableRow>)}
          {keys.length === 0 && <TableRow><TableCell colSpan={5}>No API keys yet.</TableCell></TableRow>}</TableBody></Table>
      )}
      <Dialog open={open} onClose={() => setOpen(false)} title="Create API key">
        <form onSubmit={create} className="space-y-3"><label className="text-sm font-medium">Key name</label><Input required value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. automation" /><Button className="w-full" disabled={saving}>{saving ? "Creating…" : "Create"}</Button></form>
      </Dialog>
    </div>
  );
}
