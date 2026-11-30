"use client";
import { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, XCircle } from "lucide-react";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { get } from "@/lib/api/send";
import { t } from "@/messages/fr";

type Item = { niveau: string; code: string; message: string };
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
        <div className="rounded-lg border">
          <Table>
            <TableHeader><TableRow><TableHead>{r.rubrique}</TableHead><TableHead className="text-right">{r.value}</TableHead></TableRow></TableHeader>
            <TableBody>
              {summary?.map((l) => (
                <TableRow key={l.code}>
                  <TableCell className="whitespace-normal"><span className="mr-2 font-mono text-xs text-muted-foreground">{l.numero}</span>{l.titre}</TableCell>
                  <TableCell className="text-right font-medium tabular-nums">{l.valeur}</TableCell>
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
          <ul className="flex flex-col gap-1 text-sm">{checks?.bloquants.map((c, i) => <li key={i} className="rounded border border-destructive/30 bg-destructive/5 px-3 py-1.5"><span className="mr-2 font-mono text-xs">{c.code}</span>{c.message}</li>)}</ul>
        </div>
        <div>
          <h3 className="mb-2 flex items-center gap-2 font-sans font-medium text-warning"><AlertTriangle className="size-4" /> {r.warnings} ({checks?.avertissements.length ?? "…"})</h3>
          {checks?.avertissements.length === 0 && <p className="text-sm text-muted-foreground">{r.noWarnings}</p>}
          <ul className="flex flex-col gap-1 text-sm">{checks?.avertissements.map((c, i) => <li key={i} className="rounded border border-warning/30 bg-warning/5 px-3 py-1.5"><span className="mr-2 font-mono text-xs">{c.code}</span>{c.message}</li>)}</ul>
        </div>
      </section>
    </div>
  );
}
