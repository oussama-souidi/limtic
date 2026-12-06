"use client";
import { useEffect, useId, useState } from "react";
import { browserApi } from "@/lib/api/browser";
import { t } from "@/messages/fr";

/** Search input with autocomplete (titles, keywords, authors, themes) via a native datalist. */
export function SearchBox({ defaultValue, id }: { defaultValue?: string; id?: string }) {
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
    <>
      <input
        name="q"
        type="search"
        value={value}
        onChange={(e) => setValue(e.target.value)}
        list={listId}
        autoComplete="off"
        placeholder={t.documents.search.placeholder}
        id={id}
        className="min-w-0 flex-1 bg-transparent pl-3 pr-4 text-base outline-none placeholder:text-muted-foreground focus-visible:bg-wash sm:px-5 sm:text-lg"
      />
      <datalist id={listId}>
        {options.map((o) => (
          <option key={o} value={o} />
        ))}
      </datalist>
    </>
  );
}
