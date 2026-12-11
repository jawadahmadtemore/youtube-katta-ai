"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { BarChart3, Calendar, Clapperboard, FileText, Home, Image, Key, LayoutGrid, Mic, PenLine, Search, Settings, Sparkles, Bell, Upload, Users, Youtube, Gauge, CreditCard, FileVideo } from "lucide-react";
import { cn } from "@/lib/utils";
import { useI18n } from "@/lib/i18n";

const nav = [
  { href: "/overview", key: "nav.overview", icon: Home },
  { href: "/projects", key: "nav.projects", icon: FileVideo },
  { href: "/studio", key: "nav.ai_content_studio", icon: Sparkles },
  { href: "/scripts", key: "nav.script_editor", icon: FileText },
  { href: "/storyboard", key: "nav.storyboard", icon: LayoutGrid },
  { href: "/media", key: "nav.media_library", icon: Image },
  { href: "/editor", key: "nav.video_editor", icon: Clapperboard },
  { href: "/thumbnails", key: "nav.thumbnail_studio", icon: Image },
  { href: "/seo", key: "nav.seo_tools", icon: Search },
  { href: "/channels", key: "nav.channels", icon: Youtube },
  { href: "/uploads", key: "nav.upload_manager", icon: Upload },
  { href: "/calendar", key: "nav.calendar", icon: Calendar },
  { href: "/analytics", key: "nav.analytics", icon: BarChart3 },
  { href: "/providers", key: "nav.providers", icon: PenLine },
  { href: "/api-keys", key: "nav.api_keys", icon: Key },
  { href: "/team", key: "nav.team", icon: Users },
  { href: "/notifications", key: "nav.notifications", icon: Bell },
  { href: "/usage", key: "nav.usage", icon: Gauge },
  { href: "/settings", key: "nav.settings", icon: Settings },
];

export default function Sidebar() {
  const pathname = usePathname();
  const { t } = useI18n();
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
              <item.icon className="h-4 w-4 shrink-0" /> {t(item.key)}
            </Link>
          );
        })}
      </nav>
      <div className="p-4 border-t text-xs text-muted-foreground flex items-center gap-2"><Mic className="h-4 w-4" /> {t("common.nothing_publishes_without_approval")}</div>
    </aside>
  );
}
