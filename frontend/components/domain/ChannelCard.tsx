"use client";
import { Channel } from "@/lib/types";
import { channelsApi, apiErrorMessage } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { formatNumber } from "@/lib/utils";
import { useState } from "react";
import { Youtube } from "lucide-react";

export default function ChannelCard({ channel, onChange }: { channel: Channel; onChange?: () => void }) {
  const [busy, setBusy] = useState(false); const [error, setError] = useState("");
  const disconnect = async () => { setBusy(true); setError(""); try { await channelsApi.disconnect(channel.id); onChange?.(); } catch (e) { setError(apiErrorMessage(e)); } finally { setBusy(false); } };
  return (
    <Card><CardHeader className="flex flex-row items-center gap-3"><Youtube className="h-8 w-8 text-red-600" />
      <div><CardTitle className="text-base">{channel.name}</CardTitle><p className="text-sm text-muted-foreground">{channel.handle} · {formatNumber(channel.subscribers)} subscribers</p></div>
      <Badge variant={channel.connected ? "success" : "muted"} className="ml-auto">{channel.connected ? "Connected" : "Not connected"}</Badge></CardHeader>
      <CardContent>{channel.connected && <Button variant="outline" size="sm" onClick={disconnect} disabled={busy}>Disconnect</Button>}{error && <p className="text-sm text-red-600 mt-2">{error}</p>}</CardContent></Card>
  );
}
