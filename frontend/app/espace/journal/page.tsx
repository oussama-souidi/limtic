"use client";
import { useState } from "react";
import { DataTable } from "@/components/espace/data-table";
import { selectClass } from "@/components/espace/fields";
import { EspaceTitle } from "@/components/espace/page-title";
import { useList } from "@/components/espace/use-list";
import { Input } from "@/components/ui/input";
import type { Schemas } from "@/lib/api/types";
import { t } from "@/messages/fr";

type Row = Schemas["AuditLog"];
const dt = new Intl.DateTimeFormat("fr-FR", { dateStyle: "short", timeStyle: "medium" });

export default function JournalPage() {
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [action, setAction] = useState("");
  const [depuis, setDepuis] = useState("");
  const [jusqu, setJusqu] = useState("");
  const [hideReads, setHideReads] = useState(true);
  const { data, error } = useList<Row>("/api/gestion/journal/", {
    page, page_size: 50, search, action: action || undefined, depuis: depuis || undefined,
    jusqu: jusqu || undefined, masquer_lectures: hideReads ? "true" : undefined,
  });
  const a = t.espace.audit;
  const labels = t.espace.dashboard.actions;
  const reset = <V,>(set: (v: V) => void) => (v: V) => { set(v); setPage(1); };
  return (
    <div>
      <EspaceTitle title={a.title} />
      <DataTable<Row>
        data={data} error={error} page={page} pageSize={50} onPage={setPage}
        search={search} onSearch={reset(setSearch)}
        toolbar={
          <>
            <select aria-label={a.action} className={`${selectClass} sm:w-64`} value={action} onChange={(e) => reset(setAction)(e.target.value)}>
              <option value="">{a.allActions}</option>
              {Object.entries(labels).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
            <label className="flex items-center gap-1.5 text-sm">{a.from}
              <Input type="date" value={depuis} onChange={(e) => reset(setDepuis)(e.target.value)} className="h-9 w-auto" />
            </label>
            <label className="flex items-center gap-1.5 text-sm">{a.to}
              <Input type="date" value={jusqu} onChange={(e) => reset(setJusqu)(e.target.value)} className="h-9 w-auto" />
            </label>
            <label className="flex items-center gap-2 text-sm">
              <input type="checkbox" checked={hideReads} onChange={(e) => reset(setHideReads)(e.target.checked)} className="size-4 accent-[var(--brand-ink)]" />
              {a.hideReads}
            </label>
          </>
        }
        columns={[
          { header: a.date, cell: (r) => <span className="whitespace-nowrap tabular-nums">{dt.format(new Date(r.created_at))}</span> },
          { header: a.user, cell: (r) => r.user_email ?? "—" },
          { header: a.action, cell: (r) => <span className="font-medium">{labels[r.action] ?? r.action}</span> },
          { header: a.entity, cell: (r) => <span>{a.entities[r.entity] ?? r.entity}<span className="block text-xs text-muted-foreground">{r.label}</span></span> },
          { header: a.diff, cell: (r) => r.diff ? <code className="line-clamp-2 max-w-xs text-xs">{JSON.stringify(r.diff)}</code> : "—", className: "hidden lg:table-cell" },
        ]}
      />
    </div>
  );
}
