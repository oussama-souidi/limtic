"use client";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { Tabs } from "@/components/ui/tabs";

/** Tabs whose open tab lives in the URL (`?onglet=…`), so reload, back and shared links keep it. */
export function UrlTabs({
  param = "onglet",
  defaultValue,
  values,
  ...props
}: Omit<React.ComponentProps<typeof Tabs>, "value" | "onValueChange"> & {
  param?: string;
  defaultValue: string;
  /** Allowed values; anything else in the URL falls back to the default. */
  values?: readonly string[];
}) {
  const search = useSearchParams();
  const router = useRouter();
  const pathname = usePathname();
  const fromUrl = search.get(param);
  const value = fromUrl && (!values || values.includes(fromUrl)) ? fromUrl : defaultValue;
  return (
    <Tabs
      {...props}
      value={value}
      onValueChange={(v) => {
        const next = new URLSearchParams(search);
        if (v === defaultValue) next.delete(param);
        else next.set(param, String(v));
        const qs = next.toString();
        router.replace(qs ? `${pathname}?${qs}` : pathname, { scroll: false });
      }}
    />
  );
}
