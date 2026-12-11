"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { scriptsApi, apiErrorMessage } from "@/lib/api";
import { demoScript } from "@/lib/mock-data";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { formatDate, wordCount } from "@/lib/utils";
import type { Script } from "@/lib/types";

export default function ScriptsPage() {
  const [scripts, setScripts] = useState<Script[]>([demoScript]);
  const [loading, setLoading] = useState(true); const [demo, setDemo] = useState(false); const [error, setError] = useState("");
  useEffect(() => {
    (async () => {
      try { const { data } = await scriptsApi.list(); setScripts(data); } catch (e) { setDemo(true); setError(apiErrorMessage(e)); } finally { setLoading(false); }
    })();
  }, []);
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between"><h2 className="text-2xl font-bold">Scripts</h2><Link href="/studio"><Button>Generate in Studio</Button></Link></div>
      {demo && <p className="rounded-md border border-amber-300 bg-amber-50 dark:bg-amber-950 px-3 py-2 text-sm">Demo data — API unreachable ({error}).</p>}
      {loading ? <p className="text-muted-foreground">Loading…</p> : (
        <div className="grid gap-4 sm:grid-cols-2">{scripts.map((s) => (
          <Link key={s.id} href={`/scripts/${s.id}`}><Card className="hover:shadow-md h-full"><CardHeader><CardTitle className="text-base">{s.title}</CardTitle></CardHeader>
            <CardContent className="space-y-2"><Badge variant={s.status === "approved" ? "success" : s.status === "pending" ? "warning" : "destructive"}>{s.status.replace("_", " ")}</Badge>
              <p className="text-sm text-muted-foreground line-clamp-3">{s.content}</p>
              <p className="text-xs text-muted-foreground">{wordCount(s.content)} words · {s.versions.length} version(s) · {formatDate(s.updated_at)}</p></CardContent></Card></Link>
        ))}</div>
      )}
    </div>
  );
}
