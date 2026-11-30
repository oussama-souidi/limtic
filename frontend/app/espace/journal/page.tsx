"use client";
import { useState } from "react";
import { DataTable } from "@/components/espace/data-table";
import { EspaceTitle } from "@/components/espace/page-title";
import { useList } from "@/components/espace/use-list";
import type { Schemas } from "@/lib/api/types";
import { t } from "@/messages/fr";

type Row = Schemas["AuditLog"];
const dt = new Intl.DateTimeFormat("fr-FR", { dateStyle: "short", timeStyle: "medium" });

export default function JournalPage() {
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const { data, error } = useList<Row>("/api/gestion/journal/", { page, page_size: 50, search });
  const a = t.espace.audit;
  return (
    <div>
      <EspaceTitle title={a.title} />
      <DataTable<Row>
        data={data} error={error} page={page} pageSize={50} onPage={setPage}
        search={search} onSearch={(q) => { setSearch(q); setPage(1); }}
        columns={[
          { header: a.date, cell: (r) => <span className="whitespace-nowrap tabular-nums">{dt.format(new Date(r.created_at))}</span> },
          { header: a.user, cell: (r) => r.user_email ?? "—" },
          { header: a.action, cell: (r) => <span className="font-medium">{r.action}</span> },
          { header: a.entity, cell: (r) => <span>{r.entity}<span className="block text-xs text-muted-foreground">{r.label}</span></span> },
          { header: a.diff, cell: (r) => r.diff ? <code className="line-clamp-2 max-w-xs text-xs">{JSON.stringify(r.diff)}</code> : "—", className: "hidden lg:table-cell" },
        ]}
      />
    </div>
  );
}
