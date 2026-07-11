"use client";

import "./globals.css";
import { useTranslation } from "@/hooks/useTranslation";

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const { dir, locale } = useTranslation();

  return (
    <html lang={locale} dir={dir}>
      <head>
        <title>Masar (مسار) - AI Traffic Congestion Solver</title>
        <meta name="description" content="AI Traffic Congestion Solver for Arab Cities" />
      </head>
      <body>{children}</body>
    </html>
  );
}