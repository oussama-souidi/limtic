"use client";
import { useEffect, useState } from "react";
import { Plus } from "lucide-react";
import { Button } from "@/components/ui/button";
import { ConfirmButton } from "@/components/espace/confirm-button";
import { DataTable } from "@/components/espace/data-table";
import { CheckboxField, CheckboxList, TextAreaField, TextField, formValues } from "@/components/espace/fields";
import { FormSheet, useCrud } from "@/components/espace/form-sheet";
import { EspaceTitle } from "@/components/espace/page-title";
import { useArray } from "@/components/espace/use-list";
import { getAll } from "@/lib/api/send";
import { axeSchema } from "@/lib/validate";
import type { MembreLite, Schemas } from "@/lib/api/types";
import { t } from "@/messages/fr";

type Row = Schemas["AxeAdmin"];

export default function AxesAdminPage() {
  const { data, reload } = useArray<Row>("/api/gestion/axes/");
  const crud = useCrud<Row>("/api/gestion/axes/", reload);
  const [membres, setMembres] = useState<MembreLite[]>([]);
  useEffect(() => { getAll<MembreLite>("/api/membres/").then(setMembres); }, []);
  const a = t.espace.axes;
  const row = crud.editing !== "new" ? crud.editing : null;
  const opts = membres.map((m) => [m.id, `${m.nom.toUpperCase()} ${m.prenom}`] as const);
  return (
    <div>
      <EspaceTitle title={a.title}>
        <Button onClick={() => crud.open("new")}><Plus /> {t.espace.actions.new}</Button>
      </EspaceTitle>
      <DataTable<Row>
        data={data}
        onRowClick={(r) => crud.open(r)}
        columns={[
          { header: a.intitule, cell: (r) => <span className="font-medium">{r.intitule}</span> },
          { header: a.membres, cell: (r) => r.membres?.length ?? 0 },
          { header: a.actif, cell: (r) => (r.actif ? t.espace.yes : t.espace.no) },
        ]}
      />
      <FormSheet
        open={crud.editing !== null}
        onOpenChange={(o) => !o && crud.setEditing(null)}
        title={row?.intitule ?? a.newTitle}
        errors={crud.errors}
        pending={crud.pending}
        onSubmit={(fd) => crud.save(formValues(fd, { ints: ["ordre"], bools: ["actif"], lists: ["responsables", "membres"] }), axeSchema)}
        footer={row && <ConfirmButton label={t.espace.actions.delete} title={t.espace.actions.deleteTitle} onConfirm={() => crud.remove(row)} />}
      >
        <TextField name="intitule" label={a.intitule} required defaultValue={row?.intitule} errors={crud.errors} />
        <TextAreaField name="description" label={a.description} defaultValue={row?.description} errors={crud.errors} />
        <TextAreaField name="description_pour_classement" label={a.classement} defaultValue={row?.description_pour_classement} errors={crud.errors} />
        <CheckboxList name="responsables" label={a.responsables} options={opts} defaultValue={row?.responsables ?? []} errors={crud.errors} />
        <CheckboxList name="membres" label={a.membres} options={opts} defaultValue={row?.membres ?? []} errors={crud.errors} />
        <TextField name="ordre" type="number" min={0} label={a.ordre} defaultValue={row?.ordre ?? 0} errors={crud.errors} />
        <CheckboxField name="actif" label={a.actif} defaultChecked={row?.actif ?? true} />
      </FormSheet>
    </div>
  );
}
