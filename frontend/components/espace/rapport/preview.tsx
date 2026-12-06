"use client";
import { useEffect, useState } from "react";
import { Download } from "lucide-react";
import { buttonVariants } from "@/components/ui/button";
import { get } from "@/lib/api/send";
import { t } from "@/messages/fr";

type Table = { numero: string; code: string; titre: string; colonnes: [string, string][]; lignes: Record<string, unknown>[]; total: string | null; valeur: string };
type Preview = { titre: string; entete: string[]; identite: Record<string, string>; resume: Record<string, string>; sections: { code: string; titre: string; tableaux: Table[] }[] };

/** On-screen report, same data and numbering as the generated Word file (§17.2). */
export function PreviewTab({ annee }: { annee: number }) {
  const [soumis, setSoumis] = useState(false);
  const [data, setData] = useState<Preview | null>(null);
  const r = t.reports;
  useEffect(() => {
    get<Preview>(`/api/report/${annee}/preview/`, { soumis: soumis ? "true" : undefined }).then(setData);
  }, [annee, soumis]);
  if (!data) return null;
  return (
    <div className="flex flex-col gap-6">
      <label className="flex items-center gap-2 text-sm">
        <input type="checkbox" className="size-4 accent-primary" checked={soumis} onChange={(e) => setSoumis(e.target.checked)} />
        {r.preview.withSubmitted}
      </label>
      <article className="flex flex-col gap-6 rounded-lg border bg-card p-6">
        <header className="text-center text-sm text-muted-foreground">{data.entete.map((l) => <p key={l}>{l}</p>)}</header>
        <h2 className="text-center text-2xl font-semibold">{data.titre}</h2>
        <dl className="grid gap-x-6 gap-y-1 text-sm sm:grid-cols-[auto_1fr]">
          {Object.entries({ [r.identity.universite]: data.identite.universite, [r.identity.etablissement]: data.identite.etablissement, [r.identity.denomination]: data.identite.denomination, [r.identity.code]: data.identite.code, [r.identity.chef]: data.identite.chef_nom }).map(([k, v]) => (
            <div key={k} className="contents"><dt className="font-medium">{k}</dt><dd>{v}</dd></div>
          ))}
        </dl>
        {data.sections.map((s) => (
          <section key={s.code} className="flex flex-col gap-4">
            <h3 className="border-b pb-1 text-xl font-semibold">{s.code} — {s.titre}</h3>
            {s.tableaux.map((tb) => (
              <div key={tb.code}>
                <div className="flex items-baseline justify-between gap-2">
                  <h4 className="font-sans font-medium">{tb.numero} {tb.titre}</h4>
                  <a className={buttonVariants({ variant: "ghost", size: "sm" })} href={`/api/report/${annee}/tables/${tb.code}/csv/`} aria-label={`CSV ${tb.numero}`}><Download /> CSV</a>
                </div>
                <div className="mt-2 overflow-x-auto border-y border-rule">
                  <table className="w-full text-sm">
                    <thead className="bg-muted/50"><tr>{tb.colonnes.map(([k, l]) => <th key={k} scope="col" className="p-2 text-left font-medium">{l}</th>)}</tr></thead>
                    <tbody>
                      {tb.lignes.length === 0 ? (
                        <tr><td colSpan={tb.colonnes.length} className="p-2 text-muted-foreground">{t.common.states.empty}</td></tr>
                      ) : tb.lignes.map((ln, i) => (
                        <tr key={i} className="border-t">{tb.colonnes.map(([k]) => <td key={k} className="p-2 align-top">{String(ln[k] ?? "")}</td>)}</tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                {tb.total && <p className="mt-1 text-sm font-medium">{r.preview.total(tb.total, tb.valeur)}</p>}
              </div>
            ))}
          </section>
        ))}
      </article>
    </div>
  );
}
