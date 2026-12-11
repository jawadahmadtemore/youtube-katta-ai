"use client";
import React from "react";
import { useEffect, useState } from "react";
import { channelsApi, apiErrorMessage } from "@/lib/api";
import { demoChannels } from "@/lib/mock-data";
import ChannelCard from "@/components/domain/ChannelCard";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Dialog } from "@/components/ui/dialog";
import type { Channel } from "@/lib/types";

export default function ChannelsPage() {
  const [channels, setChannels] = useState<Channel[]>(demoChannels);
  const [loading, setLoading] = useState(true); const [demo, setDemo] = useState(false); const [error, setError] = useState("");
  const [open, setOpen] = useState(false); const [name, setName] = useState(""); const [ytId, setYtId] = useState(""); const [saving, setSaving] = useState(false);
  const load = async () => { setLoading(true); try { const { data } = await channelsApi.list(); setChannels(data); setDemo(false); } catch (e) { setDemo(true); setError(apiErrorMessage(e)); } finally { setLoading(false); } };
  useEffect(() => { load(); }, []);
  const connect = async (e: React.FormEvent) => { e.preventDefault(); setSaving(true); setError(""); try { const { data } = await channelsApi.connect({ youtube_channel_id: ytId, name }); setChannels((p) => [...p, data]); setOpen(false); setName(""); setYtId(""); } catch (err) { setError(apiErrorMessage(err)); } finally { setSaving(false); } };
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between"><h2 className="text-2xl font-bold">Channels</h2><Button onClick={() => setOpen(true)}>Connect channel</Button></div>
      {demo && <p className="rounded-md border border-amber-300 bg-amber-50 dark:bg-amber-950 px-3 py-2 text-sm">Demo data — API unreachable ({error}).</p>}
      <p className="text-sm text-muted-foreground">Connect a YouTube channel via OAuth on the backend. Uploads go out as drafts until you approve publishing.</p>
      {loading ? <p className="text-muted-foreground">Loading…</p> : <div className="grid gap-4 sm:grid-cols-2">{channels.map((c) => <ChannelCard key={c.id} channel={c} onChange={load} />)}</div>}
      <Dialog open={open} onClose={() => setOpen(false)} title="Connect a YouTube channel">
        <form onSubmit={connect} className="space-y-3">
          <div><label className="text-sm font-medium">Channel name</label><Input required value={name} onChange={(e) => setName(e.target.value)} /></div>
          <div><label className="text-sm font-medium">YouTube channel ID</label><Input required value={ytId} onChange={(e) => setYtId(e.target.value)} placeholder="UC…" /></div>
          {error && <p className="text-sm text-red-600">{error}</p>}
          <Button className="w-full" disabled={saving}>{saving ? "Connecting…" : "Connect"}</Button>
        </form>
      </Dialog>
    </div>
  );
}
