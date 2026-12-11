"use client";
import React from "react";
import { useEffect, useState } from "react";
import { settingsApi, channelsApi, authApi, apiErrorMessage, setToken } from "@/lib/api";
import { demoChannels } from "@/lib/mock-data";
import { Button } from "@/components/ui/button";
import { Select } from "@/components/ui/select";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { useRouter } from "next/navigation";
import type { Channel } from "@/lib/types";

export default function SettingsPage() {
  const router = useRouter();
  const [channels, setChannels] = useState<Channel[]>(demoChannels);
  const [defaultChannel, setDefaultChannel] = useState("");
  const [autoSchedule, setAutoSchedule] = useState(false);
  const [language, setLanguage] = useState("en"); const [timezone, setTimezone] = useState("UTC");
  const [loading, setLoading] = useState(false); const [error, setError] = useState(""); const [saved, setSaved] = useState("");
  useEffect(() => {
    settingsApi.get().then((r) => { setDefaultChannel(r.data.default_channel_id || ""); setAutoSchedule(r.data.auto_schedule); setLanguage(r.data.language); setTimezone(r.data.timezone); }).catch(() => undefined);
    channelsApi.list().then((r) => setChannels(r.data)).catch(() => undefined);
  }, []);
  const save = async (e: React.FormEvent) => {
    e.preventDefault(); setLoading(true); setSaved(""); setError("");
    try { await settingsApi.update({ default_channel_id: defaultChannel || undefined, auto_schedule: autoSchedule, language, timezone }); setSaved("Settings saved."); }
    catch (err) { setError(apiErrorMessage(err)); } finally { setLoading(false); }
  };
  const logout = () => { authApi.logout(); setToken(null); router.push("/login"); };
  return (
    <div className="space-y-4 max-w-2xl">
      <h2 className="text-2xl font-bold">Settings</h2>
      <Card><CardHeader><CardTitle>Workspace</CardTitle><CardDescription>Defaults used when creating videos.</CardDescription></CardHeader>
        <CardContent><form onSubmit={save} className="space-y-4">
          <div><label className="text-sm font-medium">Default channel</label><Select value={defaultChannel} onChange={(e) => setDefaultChannel(e.target.value)}><option value="">None</option>{channels.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</Select></div>
          <div><label className="text-sm font-medium">Language</label><Select value={language} onChange={(e) => setLanguage(e.target.value)}><option value="en">English</option><option value="ps">Pashto</option><option value="fa">Dari</option></Select></div>
          <div><label className="text-sm font-medium">Timezone</label><Select value={timezone} onChange={(e) => setTimezone(e.target.value)}><option value="UTC">UTC</option><option value="Asia/Kabul">Asia/Kabul</option><option value="Asia/Karachi">Asia/Karachi</option><option value="America/New_York">America/New_York</option><option value="Europe/London">Europe/London</option></Select></div>
          <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={autoSchedule} onChange={(e) => setAutoSchedule(e.target.checked)} /> Auto-schedule approved videos</label>
          {error && <p className="text-sm text-red-600">{error}</p>}{saved && <p className="text-sm text-green-600">{saved}</p>}
          <Button disabled={loading}>{loading ? "Saving…" : "Save settings"}</Button>
        </form></CardContent></Card>
      <Card><CardHeader><CardTitle>Account</CardTitle></CardHeader><CardContent><Button variant="outline" onClick={logout}>Log out</Button></CardContent></Card>
    </div>
  );
}
