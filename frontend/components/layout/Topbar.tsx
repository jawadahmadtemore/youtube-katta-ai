"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Bell, Menu, Plus, Search } from "lucide-react";
import ThemeToggle from "./ThemeToggle";
import LanguageSwitcher from "./LanguageSwitcher";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

export default function Topbar() {
  const pathname = usePathname();
  const title = pathname.split("/").filter(Boolean).pop()?.replace(/-/g, " ") || "Overview";
  return (
    <header className="sticky top-0 z-40 flex items-center gap-3 border-b bg-background/95 backdrop-blur px-4 py-3">
      <span className="md:hidden font-bold">AI Autopilot</span>
      <h1 className="hidden md:block text-lg font-semibold capitalize">{title}</h1>
      <div className="ml-auto flex items-center gap-2">
        <div className="hidden sm:block relative">
          <Search className="absolute left-2 top-2.5 h-4 w-4 text-muted-foreground" />
          <Input placeholder="Search projects…" className="pl-8 w-56" />
        </div>
        <LanguageSwitcher />
        <ThemeToggle />
        <Link href="/notifications"><Button variant="ghost" size="icon" aria-label="Notifications"><Bell className="h-5 w-5" /></Button></Link>
        <Link href="/studio"><Button size="sm"><Plus className="h-4 w-4" /> New video</Button></Link>
      </div>
    </header>
  );
}
