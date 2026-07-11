"use client";

import { useCallback, useState } from "react";
import ar from "@/i18n/ar.json";
import en from "@/i18n/en.json";

type Locale = "ar" | "en";
type TranslationValue = string | { [key: string]: TranslationValue };

const translations: Record<Locale, Record<string, TranslationValue>> = {
  ar,
  en,
};

export function useTranslation() {
  const [locale, setLocale] = useState<Locale>("ar");

  const t = useCallback(
    (key: string): string => {
      const keys = key.split(".");
      let value: TranslationValue | undefined = translations[locale];

      for (const k of keys) {
        if (value && typeof value === "object") {
          value = (value as Record<string, TranslationValue>)[k];
        } else {
          return key;
        }
      }

      return typeof value === "string" ? value : key;
    },
    [locale]
  );

  const toggleLocale = useCallback(() => {
    setLocale((prev) => (prev === "ar" ? "en" : "ar"));
  }, []);

  const dir = locale === "ar" ? "rtl" : "ltr";

  return { t, locale, toggleLocale, dir };
}