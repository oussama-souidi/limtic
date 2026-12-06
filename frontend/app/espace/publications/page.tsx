"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Plus } from "lucide-react";
import { Button, buttonVariants } from "@/components/ui/button";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { DataTable } from "@/components/espace/data-table";
import { EspaceTitle } from "@/components/espace/page-title";
import { StatusBadge } from "@/components/espace/status-badge";
import { useList } from "@/components/espace/use-list";
import { useMe } from "@/lib/auth";
import { get, send, type Page } from "@/lib/api/send";
import type { Schemas } from "@/lib/api/types";
import { t } from "@/messages/fr";

type Row = Schemas["PublicationWrite"];
const PAGE_SIZE = 25;

export default function PublicationsAdminPage() {
  const me = useMe();
  const admin = me.role === "ADMIN" || me.role === "SUPER_ADMIN";
  const router = useRouter();
  const [statut, setStatut] = useState(admin ? "SOUMIS" : "");
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [reload, setReload] = useState(0);
  const { data, error, reload: reloadList } = useList<Row>("/api/gestion/publications/", {
    page, page_size: PAGE_SIZE, search, statut, ordering: "-modifie_le",
  });
  const [counts, setCounts] = useState<Record<string, number>>({});
  const [selected, setSelected] = useState<Set<number>>(new Set());
  useEffect(() => {
    // Tab counts: one cheap request per status.
    Promise.all(["", "BROUILLON", "SOUMIS", "VALIDE"].map((st) =>
      get<Page<Row>>(`/api/gestion/publications/?page_size=1&statut=${st}`).then((r) => [st, r?.count ?? 0] as const),
    )).then((pairs) => setCounts(Object.fromEntries(pairs)));
  }, [reload]);
  const p = t.espace.publications;
  const bulk = admin && statut === "SOUMIS";
  const rows = data?.results ?? [];
  const n = (st: string) => (counts[st] === undefined ? "" : ` (${counts[st]})`);

  async function validateSelected() {
    let ok = 0;
    for (const id of selected) if ((await send(`/api/gestion/publications/${id}/valider/`, "POST")).ok) ok++;
    toast.success(p.validatedN(ok));
    setSelected(new Set());
    reloadList();
    setReload((x) => x + 1);
  }
  const toggle = (id: number) => setSelected((s) => { const x = new Set(s); if (x.has(id)) x.delete(id); else x.add(id); return x; });
  return (
    <div>
      <EspaceTitle title={admin ? p.title : p.mine}>
        <Link href="/espace/publications/nouveau" className={buttonVariants()}>
          <Plus /> {t.espace.actions.new}
        </Link>
      </EspaceTitle>
      <Tabs value={statut} onValueChange={(v) => { setStatut(String(v)); setPage(1); }} className="mb-4">
        <TabsList>
          {admin && <TabsTrigger value="SOUMIS">{p.queue}{n("SOUMIS")}</TabsTrigger>}
          <TabsTrigger value="">{t.espace.all}{n("")}</TabsTrigger>
          <TabsTrigger value="BROUILLON">{t.espace.statut.BROUILLON}{n("BROUILLON")}</TabsTrigger>
          {!admin && <TabsTrigger value="SOUMIS">{t.espace.statut.SOUMIS}{n("SOUMIS")}</TabsTrigger>}
          <TabsTrigger value="VALIDE">{t.espace.statut.VALIDE}{n("VALIDE")}</TabsTrigger>
        </TabsList>
      </Tabs>
      <DataTable<Row>
        data={data}
        error={error}
        page={page}
        pageSize={PAGE_SIZE}
        onPage={setPage}
        search={search}
        onSearch={(q) => { setSearch(q); setPage(1); }}
        onRowClick={(r) => router.push(`/espace/publications/${r.id}`)}
        toolbar={bulk && rows.length > 0 && (
          <Button type="button" disabled={selected.size === 0} onClick={validateSelected}>{p.validateSelection(selected.size)}</Button>
        )}
        columns={[
          ...(bulk ? [{
            header: "",
            className: "w-10",
            cell: (r: Row) => (
              <input type="checkbox" aria-label={p.selectRow(r.titre)} checked={selected.has(r.id)}
                onClick={(e) => e.stopPropagation()} onChange={() => toggle(r.id)} className="size-4 accent-[var(--brand-ink)]" />
            ),
          }] : []),
          {
            header: p.titre,
            cell: (r) => (
              <div className="max-w-[15rem] whitespace-normal sm:max-w-md">
                <p className="font-medium">{r.titre}</p>
                <p className="truncate text-xs text-muted-foreground">
                  {r.auteurs_detail.map((a) => (a.membre ? `${a.membre.prenom} ${a.membre.nom}` : a.nom_externe)).join(", ")}
                </p>
                {r.motif_rejet && <p className="text-xs text-destructive">{p.rejectedBecause(r.motif_rejet)}</p>}
                <p className="mt-1 md:hidden"><StatusBadge statut={r.statut} /> <span className="ml-2 text-xs text-muted-foreground">{r.annee}</span></p>
              </div>
            ),
          },
          { header: p.type, cell: (r) => r.type_label, className: "hidden md:table-cell" },
          { header: p.annee, cell: (r) => r.annee, className: "hidden md:table-cell" },
          { header: t.espace.members.statut, cell: (r) => <StatusBadge statut={r.statut} />, className: "hidden md:table-cell" },
        ]}
      />
    </div>
  );
}
