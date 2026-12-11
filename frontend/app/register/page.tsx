"use client";
import React from "react";
import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { authApi, setToken, apiErrorMessage } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";

export default function RegisterPage() {
  const router = useRouter();
  const [name, setName] = useState(""); const [email, setEmail] = useState(""); const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false); const [error, setError] = useState("");
  const submit = async (e: React.FormEvent) => {
    e.preventDefault(); setLoading(true); setError("");
    try { const { data } = await authApi.register(name, email, password); setToken(data.access_token); router.push("/overview"); }
    catch (err) { setError(apiErrorMessage(err)); } finally { setLoading(false); }
  };
  return (
    <main className="min-h-screen flex items-center justify-center p-4 bg-background">
      <Card className="w-full max-w-md"><CardHeader><CardTitle>Create an account</CardTitle><CardDescription>Start automating your YouTube channel.</CardDescription></CardHeader>
        <CardContent><form onSubmit={submit} className="space-y-4">
          <div><label className="text-sm font-medium" htmlFor="name">Name</label><Input id="name" required value={name} onChange={(e) => setName(e.target.value)} placeholder="Your name" /></div>
          <div><label className="text-sm font-medium" htmlFor="email">Email</label><Input id="email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@example.com" /></div>
          <div><label className="text-sm font-medium" htmlFor="password">Password</label><Input id="password" type="password" required minLength={8} value={password} onChange={(e) => setPassword(e.target.value)} placeholder="At least 8 characters" /></div>
          {error && <p className="text-sm text-red-600">{error}</p>}
          <Button className="w-full" disabled={loading}>{loading ? "Creating account…" : "Register"}</Button>
          <p className="text-sm text-muted-foreground text-center">Already have an account? <Link href="/login" className="text-primary underline">Log in</Link></p>
        </form></CardContent></Card>
    </main>
  );
}
