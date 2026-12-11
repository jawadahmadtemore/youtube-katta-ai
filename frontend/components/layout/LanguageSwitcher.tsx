"use client";
import { Languages } from "lucide-react";
import { SUPPORTED_LOCALES, useI18n } from "@/lib/i18n";

/**
 * Language switcher (Step 7, v1.1): English / Pashto / Dari.
 * Persists the choice in localStorage (`yt-locale`), sets <html lang/dir>
 * (Pashto and Dari switch the layout to RTL), and notifies the rest of
 * the dashboard via the `yt-locale-change` event. Drop it into Topbar
 * (already wired) or any other header.
 */
export default function LanguageSwitcher() {
  const { locale, t, setLocale } = useI18n();
  return (
    <label className="flex items-center gap-1.5" title={t("common.language")}>
      <Languages className="h-4 w-4 text-muted-foreground" aria-hidden />
      <select
        aria-label={t("common.language")}
        value={locale}
        onChange={(e) => setLocale(e.target.value as "en" | "ps" | "fa")}
        className="h-9 rounded-md border border-input bg-background px-2 text-sm"
      >
        {SUPPORTED_LOCALES.map((l) => (
          <option key={l.code} value={l.code}>
            {l.native}
          </option>
        ))}
      </select>
    </label>
  );
}
