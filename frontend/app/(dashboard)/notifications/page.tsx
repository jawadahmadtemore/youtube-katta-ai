"use client";
import { useEffect, useState } from "react";
import { notificationsApi, apiErrorMessage } from "@/lib/api";
import { demoNotifications } from "@/lib/mock-data";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { timeAgo } from "@/lib/utils";
import { cn } from "@/lib/utils";
import type { Notification } from "@/lib/types";

export default function NotificationsPage() {
  const [items, setItems] = useState<Notification[]>(demoNotifications);
  const [loading, setLoading] = useState(true); const [demo, setDemo] = useState(false); const [error, setError] = useState("");
  useEffect(() => { notificationsApi.list().then((r) => setItems(r.data)).catch((e) => { setDemo(true); setError(apiErrorMessage(e)); }).finally(() => setLoading(false)); }, []);
  const markRead = async (id: string) => { try { await notificationsApi.markRead(id); setItems((p) => p.map((n) => n.id === id ? { ...n, read: true } : n)); } catch (e) { setError(apiErrorMessage(e)); } };
  const markAll = async () => { try { await notificationsApi.markAllRead(); setItems((p) => p.map((n) => ({ ...n, read: true }))); } catch (e) { setError(apiErrorMessage(e)); } };
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between"><h2 className="text-2xl font-bold">Notifications</h2><Button variant="outline" onClick={markAll}>Mark all read</Button></div>
      {demo && <p className="rounded-md border border-amber-300 bg-amber-50 dark:bg-amber-950 px-3 py-2 text-sm">Demo data — API unreachable ({error}).</p>}
      {error && !demo && <p className="text-sm text-red-600">{error}</p>}
      {loading ? <p className="text-muted-foreground">Loading…</p> : (
        <div className="space-y-3">{items.map((n) => (
          <Card key={n.id} className={cn(!n.read && "border-primary")}><CardContent className="p-4 flex items-start gap-3">
            <div className="flex-1"><p className="font-medium">{n.title} {!n.read && <Badge>New</Badge>}</p><p className="text-sm text-muted-foreground">{n.body}</p><p className="text-xs text-muted-foreground mt-1">{timeAgo(n.created_at)} · {n.kind}</p></div>
            {!n.read && <Button variant="outline" size="sm" onClick={() => markRead(n.id)}>Mark read</Button>}
          </CardContent></Card>
        ))}
        {items.length === 0 && <p className="text-muted-foreground">No notifications.</p>}</div>
      )}
    </div>
  );
}
