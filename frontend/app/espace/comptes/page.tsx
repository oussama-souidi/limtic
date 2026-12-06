"use client";
import { useEffect, useState } from "react";
import { Plus } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { ConfirmButton } from "@/components/espace/confirm-button";
import { DataTable } from "@/components/espace/data-table";
import { CheckboxField, SelectField, TextField, formValues } from "@/components/espace/fields";
import { FormSheet, useCrud } from "@/components/espace/form-sheet";
import { EspaceTitle } from "@/components/espace/page-title";
import { useList } from "@/components/espace/use-list";
import { getAll, send } from "@/lib/api/send";
import { compteSchema } from "@/lib/validate";
import type { MembreLite, Schemas } from "@/lib/api/types";
import { roles } from "@/lib/labels";
import { t } from "@/messages/fr";

type Row = Schemas["UserAdmin"];
const roleLabel = Object.fromEntries(roles);
const dt = new Intl.DateTimeFormat("fr-FR", { dateStyle: "short", timeStyle: "short" });

export default function ComptesPage() {
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const { data, error, reload } = useList<Row>("/api/gestion/comptes/", { page, page_size: 25, search });
  const crud = useCrud<Row>("/api/gestion/comptes/", reload);
  const [membres, setMembres] = useState<MembreLite[]>([]);
  useEffect(() => { getAll<MembreLite>("/api/membres/").then(setMembres); }, []);
  const c = t.espace.accounts;
  const row = crud.editing !== "new" ? crud.editing : null;

  async function resend(r: Row) {
    const res = await send(`/api/gestion/comptes/${r.id}/renvoyer_invitation/`, "POST");
    if (res.ok) toast.success(t.espace.toast.invited);
  }

  return (
    <div>
      <EspaceTitle title={c.title}>
        <Button onClick={() => crud.open("new")}><Plus /> {c.newTitle}</Button>
      </EspaceTitle>
      <DataTable<Row>
        data={data} error={error} page={page} pageSize={25} onPage={setPage}
        search={search} onSearch={(q) => { setSearch(q); setPage(1); }}
        onRowClick={(r) => crud.open(r)}
        columns={[
          { header: c.email, cell: (r) => <span className="font-medium">{r.email}</span> },
          { header: c.role, cell: (r) => roleLabel[r.role ?? "MEMBRE"] },
          { header: c.membre, cell: (r) => r.membre_nom ?? t.espace.none, className: "hidden md:table-cell" },
          { header: c.actif, cell: (r) => (r.is_active ? t.espace.yes : t.espace.no) },
          { header: c.lastLogin, cell: (r) => (r.last_login ? dt.format(new Date(r.last_login)) : c.never), className: "hidden lg:table-cell" },
        ]}
      />
      <FormSheet
        open={crud.editing !== null}
        onOpenChange={(o) => !o && crud.setEditing(null)}
        title={row?.email ?? c.newTitle}
        errors={crud.errors}
        pending={crud.pending}
        onSubmit={async (fd) => {
          const created = await crud.save(formValues(fd, { ints: ["membre"], bools: ["is_active"] }), compteSchema);
          if (created && !row) toast.success(t.espace.toast.invited);
        }}
        footer={row && (
          <div className="flex gap-2">
            <Button type="button" variant="outline" size="sm" onClick={() => resend(row)}>{c.resend}</Button>
            <ConfirmButton label={t.espace.actions.delete} title={t.espace.actions.deleteTitle} onConfirm={() => crud.remove(row)} />
          </div>
        )}
      >
        <TextField name="email" type="email" label={c.email} required defaultValue={row?.email} errors={crud.errors} />
        <TextField name="first_name" label={t.espace.members.prenom} defaultValue={row?.first_name} errors={crud.errors} />
        <TextField name="last_name" label={t.espace.members.nom} defaultValue={row?.last_name} errors={crud.errors} />
        <SelectField name="role" label={c.role} options={roles} defaultValue={row?.role ?? "CHERCHEUR"} errors={crud.errors} />
        <SelectField name="membre" label={c.membre} emptyLabel={t.espace.none} options={membres.map((m) => [m.id, `${m.nom.toUpperCase()} ${m.prenom}`] as const)} defaultValue={row?.membre} errors={crud.errors} />
        <CheckboxField name="is_active" label={c.actif} defaultChecked={row?.is_active ?? true} />
      </FormSheet>
    </div>
  );
}
