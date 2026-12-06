"use client";
import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Badge } from "@/components/ui/badge";
import { buttonVariants } from "@/components/ui/button";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { PageHeader } from "@/components/site/page-header";
import type { DocumentList } from "@/components/documents/types";
import { UploadZone } from "@/components/documents/upload-zone";
import { browserApi } from "@/lib/api/browser";
import { useMe } from "@/lib/auth";
import { t } from "@/messages/fr";

const a = t.documents.admin;
const PROCESSING = ["TELEVERSE", "EN_TRAITEMENT"];
const YEARS = Array.from({ length: 10 }, (_, i) => String(new Date().getFullYear() - i));
type Filters = { statut: string; type: string; annee: string; mine: boolean };

function statusVariant(statut?: string) {
  if (statut === "PUBLIE") return "default" as const;
  if (statut === "ECHEC") return "destructive" as const;
  if (statut === "A_VERIFIER") return "secondary" as const;
  return "outline" as const;
}

export default function DocumentsAdminPage() {
  const me = useMe();
  // Researchers start on their own deposits; the whole holdings stay one click away.
  const [filters, setFilters] = useState<Filters>({ statut: "", type: "", annee: "", mine: me.role === "CHERCHEUR" });
  const isAdmin = me.role === "ADMIN" || me.role === "SUPER_ADMIN";
  const [docs, setDocs] = useState<DocumentList[] | null>(null);

  const load = useCallback(async () => {
    const { data } = await browserApi.GET("/api/documents/", {
      params: {
        query: {
          statut: (filters.statut || undefined) as never,
          type: (filters.type || undefined) as never,
          annee: filters.annee ? Number(filters.annee) : undefined,
          mine: filters.mine || undefined,
          ordering: "-cree_le",
          page_size: 100,
        },
      },
    });
    setDocs(data?.results ?? []);
  }, [filters]);

  useEffect(() => {
    load();
  }, [load]);

  // Poll while something is being processed by the worker.
  const busy = docs?.some((d) => PROCESSING.includes(d.statut ?? ""));
  useEffect(() => {
    if (!busy) return;
    const timer = setInterval(load, 3000);
    return () => clearInterval(timer);
  }, [busy, load]);

  const select = (key: keyof Filters, label: string, options: readonly (readonly [string, string])[]) => (
    <label className="flex items-center gap-2 text-sm">
      <span className="text-muted-foreground">{label}</span>
      <select
        value={filters[key] as string}
        onChange={(e) => setFilters({ ...filters, [key]: e.target.value })}
        className="h-8 rounded-lg border border-input bg-background px-2 text-sm"
      >
        <option value="">{a.all}</option>
        {options.map(([v, l]) => (
          <option key={v} value={v}>
            {l}
          </option>
        ))}
      </select>
    </label>
  );

  return (
    <div className="flex flex-col gap-6">
      <PageHeader title={a.title} description={a.description} />
      <UploadZone onDone={load} />
      <div className="flex flex-wrap items-center gap-4">
        {select("statut", a.filters.statut, Object.entries(t.documents.status))}
        {select("type", a.filters.type, t.documents.types)}
        {select("annee", a.filters.annee, YEARS.map((y) => [y, y] as const))}
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={filters.mine} onChange={(e) => setFilters({ ...filters, mine: e.target.checked })} />
          {a.filters.mine}
        </label>
      </div>
      {docs === null ? (
        <p className="text-muted-foreground">{t.common.states.loading}</p>
      ) : docs.length === 0 ? (
        <p className="py-8 text-center text-muted-foreground">{a.empty}</p>
      ) : (
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>{a.columns.titre}</TableHead>
              <TableHead>{a.columns.type}</TableHead>
              <TableHead>{a.columns.annee}</TableHead>
              <TableHead>{a.columns.statut}</TableHead>
              <TableHead>{a.columns.visibilite}</TableHead>
              <TableHead>{a.columns.depot}</TableHead>
              <TableHead className="text-right">{a.columns.actions}</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {docs.map((d) => (
              <TableRow key={d.id}>
                <TableCell className="max-w-80 truncate font-medium">{d.titre || a.untitled}</TableCell>
                <TableCell>{d.type_label}</TableCell>
                <TableCell>{d.annee}</TableCell>
                <TableCell>
                  <Badge variant={statusVariant(d.statut)}>{d.statut_label}</Badge>
                </TableCell>
                <TableCell>{t.documents.visibility[d.visibilite ?? ""]}</TableCell>
                <TableCell>{new Date(d.cree_le).toLocaleDateString("fr-FR")}</TableCell>
                <TableCell className="text-right">
                  {/* Published documents are locked for non-admins (can_edit): link to the public page. */}
                  {d.statut === "PUBLIE" && !isAdmin ? (
                    <Link href={`/documents/${d.id}`} className={buttonVariants({ variant: "outline", size: "sm" })}>
                      {a.view}
                    </Link>
                  ) : (
                    <Link href={`/espace/documents/${d.id}/verifier`} className={buttonVariants({ variant: "outline", size: "sm" })}>
                      {a.verify}
                    </Link>
                  )}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      )}
    </div>
  );
}
