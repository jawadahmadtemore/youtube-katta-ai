"use client";
import React from "react";
import { useEffect, useState } from "react";
import { teamApi, apiErrorMessage } from "@/lib/api";
import { demoTeam } from "@/lib/mock-data";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Badge } from "@/components/ui/badge";
import type { TeamMember } from "@/lib/types";

export default function TeamPage() {
  const [members, setMembers] = useState<TeamMember[]>(demoTeam);
  const [email, setEmail] = useState(""); const [role, setRole] = useState("editor");
  const [loading, setLoading] = useState(true); const [demo, setDemo] = useState(false); const [error, setError] = useState(""); const [busy, setBusy] = useState(false);
  useEffect(() => { teamApi.list().then((r) => setMembers(r.data)).catch((e) => { setDemo(true); setError(apiErrorMessage(e)); }).finally(() => setLoading(false)); }, []);
  const invite = async (e: React.FormEvent) => { e.preventDefault(); setBusy(true); setError(""); try { const { data } = await teamApi.invite(email, role); setMembers((p) => [...p, data]); setEmail(""); } catch (err) { setError(apiErrorMessage(err)); } finally { setBusy(false); } };
  const remove = async (id: string) => { try { await teamApi.remove(id); setMembers((p) => p.filter((m) => m.id !== id)); } catch (e) { setError(apiErrorMessage(e)); } };
  return (
    <div className="space-y-4">
      <h2 className="text-2xl font-bold">Team</h2>
      {demo && <p className="rounded-md border border-amber-300 bg-amber-50 dark:bg-amber-950 px-3 py-2 text-sm">Demo data — API unreachable ({error}).</p>}
      <form onSubmit={invite} className="flex flex-wrap gap-2 items-end">
        <div><label className="text-sm font-medium">Email</label><Input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="teammate@example.com" /></div>
        <div><label className="text-sm font-medium">Role</label><Select value={role} onChange={(e) => setRole(e.target.value)}><option value="editor">Editor</option><option value="admin">Admin</option><option value="viewer">Viewer</option></Select></div>
        <Button disabled={busy}>{busy ? "Inviting…" : "Invite member"}</Button>
      </form>
      {error && !demo && <p className="text-sm text-red-600">{error}</p>}
      {loading ? <p className="text-muted-foreground">Loading…</p> : (
        <Table><TableHeader><TableRow><TableHead>Name</TableHead><TableHead>Email</TableHead><TableHead>Role</TableHead><TableHead>Status</TableHead><TableHead /></TableRow></TableHeader>
          <TableBody>{members.map((m) => <TableRow key={m.id}><TableCell>{m.name}</TableCell><TableCell>{m.email}</TableCell><TableCell>{m.role}</TableCell><TableCell><Badge variant={m.status === "active" ? "success" : "warning"}>{m.status}</Badge></TableCell><TableCell><Button variant="outline" size="sm" onClick={() => remove(m.id)}>Remove</Button></TableCell></TableRow>)}</TableBody></Table>
      )}
    </div>
  );
}
