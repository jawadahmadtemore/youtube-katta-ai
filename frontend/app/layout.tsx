import React from "react";
import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = { title: "YouTube AI Autopilot", description: "AI-powered YouTube automation with human approval at every stage." };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: `try{if(localStorage.getItem('yt-theme')==='dark'||(!localStorage.getItem('yt-theme')&&matchMedia('(prefers-color-scheme: dark)').matches))document.documentElement.classList.add('dark')}catch(e){}` }} />
      </head>
      <body>{children}</body>
    </html>
  );
}
