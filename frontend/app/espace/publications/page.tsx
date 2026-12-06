"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Plus } from "lucide-react";
import { buttonVariants } from "@/components/ui/button";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { DataTable } from "@/components/espace/data-table";
import { EspaceTitle } from "@/components/espace/page-title";
import { StatusBadge } from "@/components/espace/status-badge";
import { useList } from "@/components/espace/use-list";
import { useMe } from "@/lib/auth";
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
  const { data, error } = useList<Row>("/api/gestion/publications/", {
    page, page_size: PAGE_SIZE, search, statut, ordering: "-modifie_le",
  });
  const p = t.espace.publications;
  return (
    <div>
      <EspaceTitle title={admin ? p.title : p.mine}>
        <Link href="/espace/publications/nouveau" className={buttonVariants()}>
          <Plus /> {t.espace.actions.new}
        </Link>
      </EspaceTitle>
      <Tabs value={statut} onValueChange={(v) => { setStatut(String(v)); setPage(1); }} className="mb-4">
        <TabsList>
          {admin && <TabsTrigger value="SOUMIS">{p.queue}</TabsTrigger>}
          <TabsTrigger value="">{t.espace.all}</TabsTrigger>
          <TabsTrigger value="BROUILLON">{t.espace.statut.BROUILLON}</TabsTrigger>
          {!admin && <TabsTrigger value="SOUMIS">{t.espace.statut.SOUMIS}</TabsTrigger>}
          <TabsTrigger value="VALIDE">{t.espace.statut.VALIDE}</TabsTrigger>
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
        columns={[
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
