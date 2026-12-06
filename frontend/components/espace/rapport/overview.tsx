"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, XCircle } from "lucide-react";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { get } from "@/lib/api/send";
import { t } from "@/messages/fr";

type Item = { niveau: string; code: string; message: string; lien?: string };
const nf = new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 3 });
/** Plain French number formatting for computed values (`22000.000` → `22 000`). */
const num = (v: string) => (/^-?\d+(\.\d+)?$/.test(v) ? nf.format(Number(v)) : v);

function CheckRow({ c, tone }: { c: Item; tone: "destructive" | "warning" }) {
  const r = t.reports;
  return (
    <li className={`flex items-start justify-between gap-3 border-l-4 px-3 py-1.5 ${tone === "destructive" ? "border-destructive bg-destructive/5" : "border-warning bg-warning/5"}`}>
      <span><span className="field-label mr-2">{r.checkLabels[c.code] ?? c.code}</span>{c.message}</span>
      {c.lien && <Link href={c.lien} className="shrink-0 text-brand-ink hover:underline">{r.fix}</Link>}
    </li>
  );
}
type Line = { numero: string; code: string; titre: string; valeur: string };

export function OverviewTab({ annee, version }: { annee: number; version: number }) {
  const [summary, setSummary] = useState<Line[] | null>(null);
  const [checks, setChecks] = useState<{ bloquants: Item[]; avertissements: Item[] } | null>(null);
  const r = t.reports;
  useEffect(() => {
    get<Line[]>(`/api/report/${annee}/summary/`).then(setSummary);
    get<typeof checks>(`/api/report/${annee}/checks/`).then(setChecks);
  }, [annee, version]);
  return (
    <div className="grid gap-8 lg:grid-cols-2">
      <section>
        <h2 className="mb-3 text-lg font-semibold">{r.summary}</h2>
        <div className="border-t-2 border-foreground">
          <Table>
            <TableHeader><TableRow><TableHead>{r.rubrique}</TableHead><TableHead className="text-right">{r.value}</TableHead></TableRow></TableHeader>
            <TableBody>
              {summary?.map((l) => (
                <TableRow key={l.code}>
                  <TableCell className="whitespace-normal"><span className="mr-2 font-mono text-xs text-muted-foreground">{l.numero}</span>{l.titre}</TableCell>
                  <TableCell className="text-right font-medium tabular-nums">{num(l.valeur)}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      </section>
      <section className="flex flex-col gap-4">
        <h2 className="text-lg font-semibold">{r.checks}</h2>
        <div>
          <h3 className="mb-2 flex items-center gap-2 font-sans font-medium text-destructive"><XCircle className="size-4" /> {r.blocking} ({checks?.bloquants.length ?? "…"})</h3>
          {checks?.bloquants.length === 0 && <p className="flex items-center gap-2 text-sm text-success"><CheckCircle2 className="size-4" /> {r.noBlocking}</p>}
          <ul className="flex flex-col gap-1 text-sm">{checks?.bloquants.map((c, i) => <CheckRow key={i} c={c} tone="destructive" />)}</ul>
        </div>
        <div>
          <h3 className="mb-2 flex items-center gap-2 font-sans font-medium text-warning"><AlertTriangle className="size-4" /> {r.warnings} ({checks?.avertissements.length ?? "…"})</h3>
          {checks?.avertissements.length === 0 && <p className="text-sm text-muted-foreground">{r.noWarnings}</p>}
          <ul className="flex flex-col gap-1 text-sm">{checks?.avertissements.map((c, i) => <CheckRow key={i} c={c} tone="warning" />)}</ul>
        </div>
      </section>
    </div>
  );
}
