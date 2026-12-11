import Link from "next/link";
import { Play, ShieldCheck, Sparkles, BarChart3, Calendar, Youtube } from "lucide-react";

const features = [
  { icon: Sparkles, title: "AI Content Studio", text: "Topic, article, website or YouTube URL in — researched script out." },
  { icon: ShieldCheck, title: "Human approval gates", text: "12-stage pipeline. Nothing uploads or publishes without you." },
  { icon: Calendar, title: "Scheduling & calendar", text: "Plan, schedule and publish across channels." },
  { icon: BarChart3, title: "Analytics & SEO", text: "Titles, tags, thumbnails and performance in one place." },
];

export default function LandingPage() {
  return (
    <main className="min-h-screen bg-background text-foreground">
      <header className="flex items-center justify-between px-6 py-4 border-b">
        <div className="flex items-center gap-2 font-bold text-lg"><Youtube className="h-6 w-6 text-red-600" /> YouTube AI Autopilot</div>
        <div className="flex gap-2">
          <Link href="/login" className="rounded-md border px-4 py-2 text-sm">Log in</Link>
          <Link href="/register" className="rounded-md bg-primary text-primary-foreground px-4 py-2 text-sm">Get started</Link>
        </div>
      </header>
      <section className="mx-auto max-w-4xl px-6 py-20 text-center">
        <h1 className="text-4xl md:text-5xl font-bold leading-tight">Your YouTube channel, on autopilot — with you in control.</h1>
        <p className="mt-4 text-lg text-muted-foreground">AI researches, scripts, voices, edits and optimises your videos. You approve every stage before anything goes live.</p>
        <div className="mt-8 flex justify-center gap-3">
          <Link href="/register" className="rounded-md bg-primary text-primary-foreground px-6 py-3 font-medium inline-flex items-center gap-2"><Play className="h-4 w-4" /> Start creating</Link>
          <Link href="/overview" className="rounded-md border px-6 py-3 font-medium">View dashboard</Link>
        </div>
      </section>
      <section className="mx-auto max-w-5xl px-6 pb-20 grid gap-4 md:grid-cols-2">
        {features.map((f) => (
          <div key={f.title} className="rounded-lg border bg-card p-5">
            <f.icon className="h-6 w-6 text-primary" />
            <h3 className="mt-3 font-semibold">{f.title}</h3>
            <p className="text-sm text-muted-foreground mt-1">{f.text}</p>
          </div>
        ))}
      </section>
      <footer className="border-t py-6 text-center text-sm text-muted-foreground">Nothing publishes without human approval.</footer>
    </main>
  );
}
