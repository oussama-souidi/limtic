"use client";
import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { toast } from "sonner";
import { Badge } from "@/components/ui/badge";
import { Button, buttonVariants } from "@/components/ui/button";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { PageHeader } from "@/components/site/page-header";
import type { Evenement } from "@/components/documents/types";
import { formatDate } from "@/components/events/format";
import { browserApi } from "@/lib/api/browser";
import { t } from "@/messages/fr";

const a = t.events.admin;

export default function EventsAdminPage() {
  const [events, setEvents] = useState<Evenement[] | null>(null);
  const load = useCallback(async () => {
    const { data } = await browserApi.GET("/api/evenements/", { params: { query: { ordering: "-date_debut", page_size: 100 } } });
    setEvents(data?.results ?? []);
  }, []);
  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- fetch on mount and filter change
    load();
  }, [load]);

  async function remove(slug: string) {
    if (!window.confirm(a.confirmDelete)) return;
    const { error } = await browserApi.DELETE("/api/evenements/{slug}/", { params: { path: { slug } } });
    if (error) return toast.error(a.error);
    toast.success(a.deleted);
    load();
  }

  return (
    <div className="flex flex-col gap-6">
      <PageHeader title={a.title} description={a.description}>
        <Link href="/espace/evenements/nouveau" className={buttonVariants()}>
          {a.create}
        </Link>
      </PageHeader>
      {events === null ? (
        <p className="text-muted-foreground">{t.common.states.loading}</p>
      ) : events.length === 0 ? (
        <p className="py-8 text-center text-muted-foreground">{a.empty}</p>
      ) : (
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>{a.fields.titre}</TableHead>
              <TableHead>{a.fields.type}</TableHead>
              <TableHead>{a.fields.debut}</TableHead>
              <TableHead />
              <TableHead />
            </TableRow>
          </TableHeader>
          <TableBody>
            {events.map((ev) => (
              <TableRow key={ev.id}>
                <TableCell className="max-w-80 truncate font-medium">{ev.titre}</TableCell>
                <TableCell>{ev.type_label}</TableCell>
                <TableCell>{formatDate(ev.date_debut)}</TableCell>
                <TableCell>
                  <Badge variant="outline">{t.events.status[ev.statut]}</Badge>
                </TableCell>
                <TableCell className="flex justify-end gap-2">
                  <Link href={`/espace/evenements/${ev.slug}`} className={buttonVariants({ variant: "outline", size: "sm" })}>
                    {a.edit}
                  </Link>
                  <Button variant="destructive" size="sm" onClick={() => remove(ev.slug)}>
                    {a.delete}
                  </Button>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      )}
    </div>
  );
}
