"use client";
import { useState } from "react";
import { ArrowDown, ArrowUp, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import type { MembreLite } from "@/lib/api/types";
import { t } from "@/messages/fr";
import { selectClass } from "./fields";

export type AuteurValue = { membre?: number | null; nom_externe?: string };

/** Ordered author list: lab members (picker) or external names. Order = list order. */
export function AuthorsEditor({
  value,
  onChange,
  membres,
  error,
}: {
  value: AuteurValue[];
  onChange: (v: AuteurValue[]) => void;
  membres: MembreLite[];
  error?: string;
}) {
  const [externe, setExterne] = useState("");
  const p = t.espace.publications;
  const byId = new Map(membres.map((m) => [m.id, m]));
  const move = (i: number, d: number) => {
    const next = [...value];
    [next[i], next[i + d]] = [next[i + d], next[i]];
    onChange(next);
  };
  return (
    <fieldset className="flex flex-col gap-2">
      <legend className="mb-1.5 text-sm font-medium">{p.auteurs} <span aria-hidden className="text-destructive">*</span></legend>
      <ol className="flex flex-col gap-1">
        {value.map((a, i) => {
          const m = a.membre ? byId.get(a.membre) : undefined;
          const label = m ? `${m.prenom} ${m.nom}` : a.nom_externe;
          return (
            <li key={`${a.membre ?? a.nom_externe}-${i}`} className="flex items-center gap-2 rounded-lg border px-3 py-1.5 text-sm">
              <span className="w-5 text-muted-foreground">{i + 1}.</span>
              <span className="flex-1">
                {label} {m && <span className="text-xs text-brand-ink">(LIMTIC)</span>}
              </span>
              <Button type="button" variant="ghost" size="icon-sm" aria-label={`${p.moveUp} ${label}`} disabled={i === 0} onClick={() => move(i, -1)}><ArrowUp /></Button>
              <Button type="button" variant="ghost" size="icon-sm" aria-label={`${p.moveDown} ${label}`} disabled={i === value.length - 1} onClick={() => move(i, 1)}><ArrowDown /></Button>
              <Button type="button" variant="ghost" size="icon-sm" aria-label={`${p.remove} ${label}`} onClick={() => onChange(value.filter((_, j) => j !== i))}><X /></Button>
            </li>
          );
        })}
      </ol>
      <div className="flex flex-wrap gap-2">
        <select
          aria-label={p.addMember}
          className={`${selectClass} sm:w-72`}
          value=""
          onChange={(e) => e.target.value && onChange([...value, { membre: Number(e.target.value) }])}
        >
          <option value="">{p.addMember}…</option>
          {membres
            .filter((m) => !value.some((a) => a.membre === m.id))
            .map((m) => <option key={m.id} value={m.id}>{m.nom.toUpperCase()} {m.prenom}</option>)}
        </select>
        <div className="flex flex-1 gap-2">
          <Input aria-label={p.externalName} placeholder={p.externalName} value={externe} onChange={(e) => setExterne(e.target.value)} className="h-9" />
          <Button
            type="button"
            variant="outline"
            disabled={!externe.trim()}
            onClick={() => { onChange([...value, { nom_externe: externe.trim() }]); setExterne(""); }}
          >
            {p.addExternal}
          </Button>
        </div>
      </div>
      {error && <p role="alert" className="text-xs text-destructive">{error}</p>}
    </fieldset>
  );
}
