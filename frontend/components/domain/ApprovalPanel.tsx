"use client";
import { useState } from "react";
import { Approval, ApprovalStatus } from "@/lib/types";
import { approvalsApi, apiErrorMessage } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Badge } from "@/components/ui/badge";
import { ShieldAlert } from "lucide-react";

export default function ApprovalPanel({ approval, onDecided }: { approval: Approval; onDecided?: (a: Approval) => void }) {
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [done, setDone] = useState<ApprovalStatus | null>(null);
  const decide = async (decision: ApprovalStatus) => {
    setBusy(true); setError("");
    try {
      const { data } = await approvalsApi.decide(approval.id, decision, note || undefined);
      setDone(decision); onDecided?.(data);
    } catch (e) { setError(apiErrorMessage(e)); } finally { setBusy(false); }
  };
  const status = done || approval.status;
  return (
    <Card className="border-amber-300 dark:border-amber-800">
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-base"><ShieldAlert className="h-5 w-5 text-amber-600" /> {approval.kind === "upload" ? "Upload approval" : approval.kind === "publish" ? "Publish approval" : `${approval.kind} approval`} <Badge variant={status === "approved" ? "success" : status === "pending" ? "warning" : "destructive"}>{status.replace("_", " ")}</Badge></CardTitle>
        <CardDescription>Stage: {approval.stage.replace("_", " ")} · Requested by {approval.requested_by}. Upload and publish are separate gates — approving one does not approve the other.</CardDescription>
      </CardHeader>
      <CardContent className="space-y-3">
        {approval.note && <p className="text-sm">Note: {approval.note}</p>}
        {status === "pending" ? (
          <>
            <Textarea placeholder="Decision note (optional)…" value={note} onChange={(e) => setNote(e.target.value)} />
            <div className="flex flex-wrap gap-2">
              <Button size="sm" onClick={() => decide("approved")} disabled={busy}>Approve {approval.kind}</Button>
              <Button size="sm" variant="outline" onClick={() => decide("revision_requested")} disabled={busy}>Request revision</Button>
              <Button size="sm" variant="destructive" onClick={() => decide("rejected")} disabled={busy}>Reject</Button>
            </div>
          </>
        ) : <p className="text-sm text-muted-foreground">Decided: {status.replace("_", " ")}{approval.decided_at ? ` · ${approval.decided_at}` : ""}</p>}
        {error && <p className="text-sm text-red-600">{error}</p>}
      </CardContent>
    </Card>
  );
}
