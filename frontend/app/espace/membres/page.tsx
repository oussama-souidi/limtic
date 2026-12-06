"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useRef, useState } from "react";
import { Download, Plus, Upload } from "lucide-react";
import { toast } from "sonner";
import { Button, buttonVariants } from "@/components/ui/button";
import { DataTable } from "@/components/espace/data-table";
import { selectClass } from "@/components/espace/fields";
import { EspaceTitle } from "@/components/espace/page-title";
import { useList } from "@/components/espace/use-list";
import { send } from "@/lib/api/send";
import type { Schemas } from "@/lib/api/types";
import { categories, categoryLabel, grades } from "@/lib/labels";
import { t } from "@/messages/fr";

type Row = Schemas["MembreAdmin"];
const PAGE_SIZE = 25;
const gradeLabel = Object.fromEntries(grades);

export default function MembresPage() {
  const router = useRouter();
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [categorie, setCategorie] = useState("");
  const [statut, setStatut] = useState("ACTIF");
  const [ordering, setOrdering] = useState("nom");
  const { data, error, reload } = useList<Row>("/api/gestion/membres/", {
    page, page_size: PAGE_SIZE, search, categorie, statut, ordering,
  });
  const file = useRef<HTMLInputElement>(null);
  const [report, setReport] = useState<{ ligne: number; statut: string; erreurs?: unknown }[] | null>(null);
  const m = t.espace.members;

  async function importCsv(f: File) {
    const fd = new FormData();
    fd.append("fichier", f);
    const r = await send<{ importees: number; lignes: typeof report }>("/api/gestion/membres/import/", "POST", fd);
    if (r.ok) {
      toast.success(t.espace.toast.imported(r.data.importees));
      setReport(r.data.lignes);
      reload();
    } else toast.error(r.errors.detail ?? t.espace.toast.error);
  }

  return (
    <div>
      <EspaceTitle title={m.title}>
        <a href={`/api/gestion/membres/export/csv/?categorie=${categorie}`} className={buttonVariants({ variant: "outline" })}>
          <Download /> {t.espace.actions.export}
        </a>
        <Button variant="outline" onClick={() => file.current?.click()}>
          <Upload /> {t.espace.actions.import}
        </Button>
        <input ref={file} type="file" accept=".csv,text/csv" hidden onChange={(e) => e.target.files?.[0] && importCsv(e.target.files[0])} />
        <Link href="/espace/membres/nouveau" className={buttonVariants()}>
          <Plus /> {t.espace.actions.new}
        </Link>
      </EspaceTitle>
      {report && (
        <details open className="mb-4 bg-wash p-3 text-sm">
          <summary className="cursor-pointer font-medium">{m.importReport}</summary>
          <ul className="mt-2 max-h-48 overflow-y-auto">
            {report.map((r) => (
              <li key={r.ligne} className={r.statut === "importee" ? "text-success" : "text-destructive"}>
                {m.line} {r.ligne} : {r.statut} {r.erreurs ? JSON.stringify(r.erreurs) : ""}
              </li>
            ))}
          </ul>
        </details>
      )}
      <DataTable<Row>
        data={data}
        error={error}
        page={page}
        pageSize={PAGE_SIZE}
        onPage={setPage}
        search={search}
        onSearch={(q) => { setSearch(q); setPage(1); }}
        onRowClick={(r) => router.push(`/espace/membres/${r.id}`)}
        toolbar={
          <>
            <select aria-label={m.categorie} className={`${selectClass} sm:w-56`} value={categorie} onChange={(e) => { setCategorie(e.target.value); setPage(1); }}>
              <option value="">{m.allCategories}</option>
              {categories.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
            </select>
            <select aria-label={m.statut} className={`${selectClass} sm:w-40`} value={statut} onChange={(e) => { setStatut(e.target.value); setPage(1); }}>
              <option value="">{m.allStatuts}</option>
              {Object.entries(m.statuts).map(([v, l]) => <option key={v} value={v}>{l}</option>)}
            </select>
            <select aria-label={m.sort} className={`${selectClass} sm:w-48`} value={ordering} onChange={(e) => { setOrdering(e.target.value); setPage(1); }}>
              {Object.entries(m.sorts).map(([v, l]) => <option key={v} value={v}>{l}</option>)}
            </select>
          </>
        }
        columns={[
          { header: m.nom, cell: (r) => <span className="font-medium">{r.nom.toUpperCase()} {r.prenom}</span> },
          { header: m.categorie, cell: (r) => categoryLabel[r.categorie] },
          { header: m.grade, cell: (r) => (r.grade ? gradeLabel[r.grade] : t.espace.none), className: "hidden md:table-cell" },
          { header: m.email, cell: (r) => <span className="text-sm">{r.email || t.espace.none}</span>, className: "hidden xl:table-cell" },
          { header: m.statut, cell: (r) => m.statuts[r.statut as keyof typeof m.statuts] ?? r.statut, className: "hidden md:table-cell" },
          {
            header: m.account,
            className: "hidden lg:table-cell",
            cell: (r) => (r.a_un_compte ? t.espace.yes : (
              <Link href={`/espace/comptes?membre=${r.id}`} onClick={(e) => e.stopPropagation()} className="text-brand-ink hover:underline">{t.espace.invite}</Link>
            )),
          },
        ]}
      />
    </div>
  );
}
