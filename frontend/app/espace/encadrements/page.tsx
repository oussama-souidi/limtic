"use client";
import { useEffect, useState } from "react";
import { Plus } from "lucide-react";
import { Button } from "@/components/ui/button";
import { ConfirmButton } from "@/components/espace/confirm-button";
import { DataTable } from "@/components/espace/data-table";
import { CheckboxList, SelectField, TextField, formValues } from "@/components/espace/fields";
import { FormSheet, useCrud } from "@/components/espace/form-sheet";
import { EspaceTitle } from "@/components/espace/page-title";
import { useList } from "@/components/espace/use-list";
import { getAll } from "@/lib/api/send";
import { encadrementSchema } from "@/lib/validate";
import type { MembreLite, Schemas } from "@/lib/api/types";
import { encadrementStatuts, encadrementTypes } from "@/lib/labels";
import { t } from "@/messages/fr";

type Row = Schemas["EncadrementWrite"];
const typeLabel = Object.fromEntries(encadrementTypes);
const statutLabel = Object.fromEntries(encadrementStatuts);

export default function EncadrementsPage() {
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const { data, error, reload } = useList<Row>("/api/gestion/encadrements/", { page, page_size: 25, search });
  const crud = useCrud<Row>("/api/gestion/encadrements/", reload);
  const [membres, setMembres] = useState<MembreLite[]>([]);
  const [type, setType] = useState("THESE");
  useEffect(() => { getAll<MembreLite>("/api/membres/").then(setMembres); }, []);
  const s = t.espace.supervisions;
  const row = crud.editing !== "new" ? crud.editing : null;
  const etudiants = membres.filter((m) => m.categorie === (type === "THESE" ? "DOCTORANT" : "MASTERIEN"));
  const encadrants = membres.filter((m) => m.categorie === "ENSEIGNANT_CHERCHEUR" || m.categorie === "CADRE_ASSIMILE");

  return (
    <div>
      <EspaceTitle title={s.title}>
        <Button onClick={() => { setType("THESE"); crud.open("new"); }}><Plus /> {t.espace.actions.new}</Button>
      </EspaceTitle>
      <DataTable<Row>
        empty={t.espace.supervisions.empty}
        data={data} error={error} page={page} pageSize={25} onPage={setPage}
        search={search} onSearch={(q) => { setSearch(q); setPage(1); }}
        onRowClick={(r) => { setType(r.type); crud.open(r); }}
        columns={[
          { header: s.etudiant, cell: (r) => <span className="font-medium">{r.etudiant_detail.prenom} {r.etudiant_detail.nom}</span> },
          { header: s.type, cell: (r) => typeLabel[r.type] },
          { header: s.sujet, cell: (r) => <span className="line-clamp-2 max-w-sm">{r.sujet}</span>, className: "hidden md:table-cell" },
          { header: s.encadrants, cell: (r) => r.encadrants_detail.map((e) => e.nom).join(", "), className: "hidden lg:table-cell" },
          {
            header: s.statut,
            cell: (r) => (
              <span className="flex flex-wrap items-center gap-2">
                {statutLabel[r.statut ?? "EN_COURS"]}
                {r.annee_en_cours != null && <span className="text-xs text-muted-foreground">{s.year(r.annee_en_cours)}</span>}
                {r.depassement && (
                  <span className="font-display border-2 border-warning px-1.5 py-px text-[0.6875rem] leading-4 font-medium tracking-[0.08em] text-warning uppercase">
                    {s.overrun}
                  </span>
                )}
              </span>
            ),
          },
        ]}
      />
      <FormSheet
        open={crud.editing !== null}
        onOpenChange={(o) => !o && crud.setEditing(null)}
        title={row ? `${row.etudiant_detail.prenom} ${row.etudiant_detail.nom}` : s.newTitle}
        errors={crud.errors}
        pending={crud.pending}
        onSubmit={(fd) => crud.save(formValues(fd, { ints: ["etudiant", "annee_premiere_inscription"], lists: ["encadrants"], nullable: ["date_soutenance"] }), encadrementSchema)}
        footer={row && <ConfirmButton label={t.espace.actions.delete} title={t.espace.actions.deleteTitle} onConfirm={() => crud.remove(row)} />}
      >
        <SelectField name="type" label={s.type} options={encadrementTypes} defaultValue={row?.type ?? type} onChange={setType} errors={crud.errors} />
        <SelectField key={type} name="etudiant" label={s.etudiant} required emptyLabel="—" options={etudiants.map((m) => [m.id, `${m.nom.toUpperCase()} ${m.prenom}`] as const)} defaultValue={row?.etudiant} errors={crud.errors} />
        <TextField name="sujet" label={s.sujet} required defaultValue={row?.sujet} errors={crud.errors} />
        <CheckboxList name="encadrants" label={s.encadrants} options={encadrants.map((m) => [m.id, `${m.nom.toUpperCase()} ${m.prenom}`] as const)} defaultValue={row?.encadrants ?? []} errors={crud.errors} />
        <TextField name="annee_premiere_inscription" type="number" label={s.annee} required min={1990} max={2100} defaultValue={row?.annee_premiere_inscription ?? new Date().getFullYear()} errors={crud.errors} />
        {type === "MASTERE" && <TextField name="promotion" label={s.promotion} defaultValue={row?.promotion} placeholder="2025-2026" errors={crud.errors} />}
        <SelectField name="statut" label={s.statut} options={encadrementStatuts} defaultValue={row?.statut ?? "EN_COURS"} errors={crud.errors} />
        <TextField name="date_soutenance" type="date" label={s.dateSoutenance} defaultValue={row?.date_soutenance} errors={crud.errors} />
        <TextField name="mention" label={s.mention} defaultValue={row?.mention} errors={crud.errors} />
      </FormSheet>
    </div>
  );
}
