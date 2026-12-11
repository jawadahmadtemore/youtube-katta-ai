"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { BarChart3, Calendar, Clapperboard, FileText, Home, Image, Key, LayoutGrid, Mic, PenLine, Search, Settings, Sparkles, Bell, Upload, Users, Youtube, Gauge, CreditCard, FolderVideo } from "lucide-react";
import { cn } from "@/lib/utils";

const nav = [
  { href: "/overview", label: "Overview", icon: Home },
  { href: "/projects", label: "Projects", icon: FolderVideo },
  { href: "/studio", label: "AI Studio", icon: Sparkles },
  { href: "/scripts", label: "Scripts", icon: FileText },
  { href: "/storyboard", label: "Storyboard", icon: LayoutGrid },
  { href: "/media", label: "Media Library", icon: Image },
  { href: "/editor", label: "Video Editor", icon: Clapperboard },
  { href: "/thumbnails", label: "Thumbnails", icon: Image },
  { href: "/seo", label: "SEO", icon: Search },
  { href: "/channels", label: "Channels", icon: Youtube },
  { href: "/uploads", label: "Uploads", icon: Upload },
  { href: "/calendar", label: "Calendar", icon: Calendar },
  { href: "/analytics", label: "Analytics", icon: BarChart3 },
  { href: "/providers", label: "AI Providers", icon: PenLine },
  { href: "/api-keys", label: "API Keys", icon: Key },
  { href: "/team", label: "Team", icon: Users },
  { href: "/notifications", label: "Notifications", icon: Bell },
  { href: "/usage", label: "Usage", icon: Gauge },
  { href: "/settings", label: "Settings", icon: Settings },
];

export default function Sidebar() {
  const pathname = usePathname();
  return (
    <aside className="hidden md:flex w-60 shrink-0 flex-col border-r bg-card min-h-screen sticky top-0 h-screen">
      <Link href="/overview" className="flex items-center gap-2 px-5 py-4 font-bold text-lg border-b">
        <Youtube className="h-6 w-6 text-red-600" /> AI Autopilot
      </Link>
      <nav className="flex-1 overflow-y-auto p-3 space-y-1">
        {nav.map((item) => {
          const active = pathname === item.href || pathname.startsWith(item.href + "/");
          return (
            <Link key={item.href} href={item.href} className={cn("flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium", active ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:bg-accent hover:text-foreground")}>
              <item.icon className="h-4 w-4 shrink-0" /> {item.label}
            </Link>
          );
        })}
      </nav>
      <div className="p-4 border-t text-xs text-muted-foreground flex items-center gap-2"><Mic className="h-4 w-4" /> Nothing publishes without approval.</div>
    </aside>
  );
}
