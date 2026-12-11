"use client";
import React from "react";
import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { authApi, setToken, apiErrorMessage } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState(""); const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false); const [error, setError] = useState("");
  const submit = async (e: React.FormEvent) => {
    e.preventDefault(); setLoading(true); setError("");
    try { const { data } = await authApi.login(email, password); setToken(data.access_token); router.push("/overview"); }
    catch (err) { setError(apiErrorMessage(err)); } finally { setLoading(false); }
  };
  return (
    <main className="min-h-screen flex items-center justify-center p-4 bg-background">
      <Card className="w-full max-w-md"><CardHeader><CardTitle>Log in</CardTitle><CardDescription>Access your YouTube AI Autopilot workspace.</CardDescription></CardHeader>
        <CardContent><form onSubmit={submit} className="space-y-4">
          <div><label className="text-sm font-medium" htmlFor="email">Email</label><Input id="email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@example.com" /></div>
          <div><label className="text-sm font-medium" htmlFor="password">Password</label><Input id="password" type="password" required value={password} onChange={(e) => setPassword(e.target.value)} /></div>
          {error && <p className="text-sm text-red-600">{error}</p>}
          <Button className="w-full" disabled={loading}>{loading ? "Logging in…" : "Log in"}</Button>
          <p className="text-sm text-muted-foreground text-center">No account? <Link href="/register" className="text-primary underline">Register</Link></p>
        </form></CardContent></Card>
    </main>
  );
}
