"use client";
import { useEffect, useId, useState } from "react";
import { Search } from "lucide-react";
import { Input } from "@/components/ui/input";
import { browserApi } from "@/lib/api/browser";
import { t } from "@/messages/fr";

/** Search input with autocomplete (titles, keywords, authors, themes) via a native datalist. */
export function SearchBox({ defaultValue }: { defaultValue?: string }) {
  const listId = useId();
  const [value, setValue] = useState(defaultValue ?? "");
  const [options, setOptions] = useState<string[]>([]);

  useEffect(() => {
    if (value.trim().length < 2) return;
    const timer = setTimeout(async () => {
      const { data } = await browserApi.GET("/api/search/suggest/", { params: { query: { q: value } } });
      if (!data) return;
      const items = data.suggestions.map((s) => s.libelle);
      if (data.vouliez_vous_dire) items.unshift(data.vouliez_vous_dire);
      setOptions([...new Set(items)]);
    }, 150);
    return () => clearTimeout(timer);
  }, [value]);

  return (
    <label className="relative min-w-56 flex-1">
      <span className="sr-only">{t.common.actions.search}</span>
      <Search className="pointer-events-none absolute left-2.5 top-2.5 size-4 text-muted-foreground" />
      <Input
        name="q"
        type="search"
        value={value}
        onChange={(e) => setValue(e.target.value)}
        list={listId}
        autoComplete="off"
        placeholder={t.documents.search.placeholder}
        className="h-9 pl-8"
      />
      <datalist id={listId}>
        {options.map((o) => (
          <option key={o} value={o} />
        ))}
      </datalist>
    </label>
  );
}
