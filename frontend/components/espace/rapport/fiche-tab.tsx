"use client";
import { useState } from "react";
import { Plus } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { ConfirmButton } from "@/components/espace/confirm-button";
import { DataTable } from "@/components/espace/data-table";
import { CheckboxList, SelectField, TextAreaField, TextField, formValues } from "@/components/espace/fields";
import { FormSheet, useCrud } from "@/components/espace/form-sheet";
import { StatusBadge } from "@/components/espace/status-badge";
import { useList } from "@/components/espace/use-list";
import { useMe } from "@/lib/auth";
import { send } from "@/lib/api/send";
import type { MembreLite } from "@/lib/api/types";
import { t } from "@/messages/fr";

export type FieldSpec =
  | { name: string; label: string; kind: "text" | "number" | "date" | "textarea"; required?: boolean }
  | { name: string; label: string; kind: "select"; options: readonly (readonly [string, string])[]; required?: boolean }
  | { name: string; label: string; kind: "member"; required?: boolean }
  | { name: string; label: string; kind: "members" };

type Row = { id: number; statut: string; motif_rejet?: string; annee: number } & Record<string, unknown>;

/** Generic list + form for a report record type (F10–F12, F16, F17) with its workflow. */
export function FicheTab({
  endpoint,
  annee,
  fields,
  columns,
  membres,
  empty,
}: {
  endpoint: string;
  annee: number;
  fields: FieldSpec[];
  columns: [string, string][];
  membres: MembreLite[];
  empty?: string;
}) {
  const me = useMe();
  const admin = me.role === "ADMIN" || me.role === "SUPER_ADMIN";
  const { data, error, reload } = useList<Row>(endpoint, { annee, page_size: 100 });
  const crud = useCrud<Row>(endpoint, reload);
  const [motif, setMotif] = useState("");
  const row = crud.editing !== "new" ? crud.editing : null;
  const editable = !row || admin ? row?.statut !== "VERROUILLE" : row.statut === "BROUILLON";
  const memberOpts = membres.map((m) => [m.id, `${m.nom.toUpperCase()} ${m.prenom}`] as const);

  async function act(action: string, body?: Record<string, unknown>) {
    if (!row) return;
    const r = await send(`${endpoint}${row.id}/${action}/`, "POST", body);
    if (r.ok) { toast.success(t.espace.toast.saved); crud.setEditing(null); reload(); }
    else toast.error(r.errors.detail ?? r.errors.motif ?? t.espace.toast.error);
  }

  return (
    <div className="flex flex-col gap-3">
      <div className="flex justify-end">
        <Button onClick={() => crud.open("new")}><Plus /> {t.espace.actions.new}</Button>
      </div>
      <DataTable<Row>
        empty={empty}
        data={data}
        error={error}
        onRowClick={(r) => { setMotif(""); crud.open(r); }}
        columns={[
          ...columns.map(([key, header]) => ({ header, cell: (r: Row) => String(r[key] ?? "") })),
          { header: t.reports.fields.statut, cell: (r: Row) => <StatusBadge statut={r.statut} /> },
        ]}
      />
      <FormSheet
        open={crud.editing !== null}
        onOpenChange={(o) => !o && crud.setEditing(null)}
        title={row ? String(row[columns[0][0]] ?? "") : t.espace.actions.new}
        description={row?.motif_rejet ? t.espace.publications.rejectedBecause(row.motif_rejet) : undefined}
        errors={crud.errors}
        pending={crud.pending}
        onSubmit={(fd) => {
          if (!editable) return;
          const v = formValues(fd, {
            ints: ["annee", ...fields.filter((f) => f.kind === "member").map((f) => f.name)],
            lists: fields.filter((f) => f.kind === "members").map((f) => f.name),
            nullable: fields.filter((f) => f.kind === "date").map((f) => f.name),
          });
          crud.save(v);
        }}
        footer={row && (
          <div className="flex flex-wrap gap-2">
            {row.statut === "BROUILLON" && (
              <Button type="button" variant="outline" size="sm" onClick={() => act("soumettre")}>
                {admin ? t.espace.actions.validate : t.espace.actions.submit}
              </Button>
            )}
            {admin && row.statut === "SOUMIS" && (
              <Button type="button" variant="outline" size="sm" onClick={() => act("valider")}>{t.espace.actions.validate}</Button>
            )}
            {editable && <ConfirmButton label={t.espace.actions.delete} title={t.espace.actions.deleteTitle} onConfirm={() => crud.remove(row)} />}
          </div>
        )}
      >
        <fieldset disabled={!editable} className="flex flex-col gap-4">
          <TextField name="annee" type="number" label={t.reports.fields.annee} required defaultValue={row?.annee ?? annee} errors={crud.errors} />
          {fields.map((f) => {
            const value = row?.[f.name];
            switch (f.kind) {
              case "textarea":
                return <TextAreaField key={f.name} name={f.name} label={f.label} required={f.required} defaultValue={value as string} errors={crud.errors} />;
              case "select":
                return <SelectField key={f.name} name={f.name} label={f.label} required={f.required} options={f.options} emptyLabel={f.required ? undefined : "—"} defaultValue={value as string} errors={crud.errors} />;
              case "member":
                return <SelectField key={f.name} name={f.name} label={f.label} required={f.required} emptyLabel="—" options={memberOpts} defaultValue={value as number} errors={crud.errors} />;
              case "members":
                return <CheckboxList key={f.name} name={f.name} label={f.label} options={memberOpts} defaultValue={(value as number[]) ?? []} errors={crud.errors} />;
              default:
                return <TextField key={f.name} name={f.name} type={f.kind} label={f.label} required={f.required} defaultValue={value as string} errors={crud.errors} />;
            }
          })}
        </fieldset>
        {admin && row && (row.statut === "SOUMIS" || row.statut === "VALIDE") && (
          <div className="flex items-end gap-2 bg-wash p-3">
            <label className="flex flex-1 flex-col gap-1 text-sm">
              {t.espace.publications.rejectReason}
              <input value={motif} onChange={(e) => setMotif(e.target.value)} className="h-9 rounded-lg border border-input bg-background px-2.5" />
            </label>
            <Button type="button" variant="destructive" size="sm" disabled={motif.trim().length < 3} onClick={() => act("rejeter", { motif })}>
              {t.espace.actions.reject}
            </Button>
          </div>
        )}
      </FormSheet>
    </div>
  );
}
