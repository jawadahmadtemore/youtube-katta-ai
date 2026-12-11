/**
 * Lightweight i18n for the dashboard (Step 7, v1.1).
 *
 * Locales live in `frontend/locales/{en,ps,fa}.json`. No external i18n
 * dependency: strings are looked up by dotted key (e.g. "nav.overview")
 * with English as the fallback. The active locale is stored in
 * localStorage under `yt-locale`; changing it sets <html lang/dir>
 * (Pashto and Dari are right-to-left) and fires a `yt-locale-change`
 * event so every component using `useI18n` re-renders.
 */
"use client";
import { useEffect, useState } from "react";
import en from "../locales/en.json";
import ps from "../locales/ps.json";
import fa from "../locales/fa.json";

export type Locale = "en" | "ps" | "fa";

export const SUPPORTED_LOCALES: { code: Locale; label: string; native: string }[] = [
  { code: "en", label: "English", native: "English" },
  { code: "ps", label: "Pashto", native: "پښتو" },
  { code: "fa", label: "Dari", native: "دری" },
];

export const RTL_LOCALES: Locale[] = ["ps", "fa"];

const MESSAGES: Record<Locale, Record<string, unknown>> = { en, ps, fa };
const LOCALE_KEY = "yt-locale";
export const LOCALE_CHANGE_EVENT = "yt-locale-change";

export function isLocale(value: string | null | undefined): value is Locale {
  return value === "en" || value === "ps" || value === "fa";
}

export function getStoredLocale(): Locale {
  if (typeof window === "undefined") return "en";
  return isLocale(window.localStorage.getItem(LOCALE_KEY)) ? (window.localStorage.getItem(LOCALE_KEY) as Locale) : "en";
}

export function isRTL(locale: Locale): boolean {
  return RTL_LOCALES.includes(locale);
}

/** Apply a locale to the document and persist it. */
export function setLocale(locale: Locale): void {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(LOCALE_KEY, locale);
  document.documentElement.lang = locale;
  document.documentElement.dir = isRTL(locale) ? "rtl" : "ltr";
  window.dispatchEvent(new CustomEvent(LOCALE_CHANGE_EVENT, { detail: locale }));
}

function lookup(messages: Record<string, unknown>, key: string): string | undefined {
  let node: unknown = messages;
  for (const part of key.split(".")) {
    if (typeof node !== "object" || node === null) return undefined;
    node = (node as Record<string, unknown>)[part];
  }
  return typeof node === "string" ? node : undefined;
}

/** Translate `key` for `locale`, falling back to English, then the key itself. */
export function t(key: string, locale: Locale = "en"): string {
  return lookup(MESSAGES[locale], key) ?? lookup(MESSAGES.en, key) ?? key;
}

/** React hook: current locale + translator, re-renders on locale change. */
export function useI18n(): { locale: Locale; t: (key: string) => string; setLocale: (l: Locale) => void } {
  const [locale, setLocaleState] = useState<Locale>("en");
  useEffect(() => {
    const stored = getStoredLocale();
    setLocaleState(stored);
    document.documentElement.lang = stored;
    document.documentElement.dir = isRTL(stored) ? "rtl" : "ltr";
    const onChange = (e: Event) => setLocaleState((e as CustomEvent<Locale>).detail);
    window.addEventListener(LOCALE_CHANGE_EVENT, onChange);
    return () => window.removeEventListener(LOCALE_CHANGE_EVENT, onChange);
  }, []);
  return { locale, t: (key: string) => t(key, locale), setLocale: (l: Locale) => { setLocale(l); } };
}
