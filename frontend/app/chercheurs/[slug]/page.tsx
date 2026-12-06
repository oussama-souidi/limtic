import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ExternalLink, Mail, MapPin, Phone } from "lucide-react";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { UrlTabs } from "@/components/site/url-tabs";
import { PublicationItem } from "@/components/site/publication-item";
import { api } from "@/lib/api/server";
import type { MembreDetail } from "@/lib/api/types";
import { initials, mediaUrl } from "@/lib/media";
import { t } from "@/messages/fr";

async function getMembre(slug: string) {
  const { data } = await api.GET("/api/membres/{slug}/", { params: { path: { slug } } });
  return data;
}

export async function generateMetadata({ params }: PageProps<"/chercheurs/[slug]">): Promise<Metadata> {
  const m = await getMembre((await params).slug);
  return { title: m ? `${m.prenom} ${m.nom}` : t.common.nav.researchers };
}

export default async function ResearcherPage({ params }: PageProps<"/chercheurs/[slug]">) {
  const { slug } = await params;
  const [m, pubs] = await Promise.all([
    getMembre(slug),
    api.GET("/api/publications/", { params: { query: { auteur: slug, page_size: 100 } } }),
  ]);
  if (!m) notFound();
  const r = t.public.researchers;
  const links = [
    ["Google Scholar", m.google_scholar_url],
    ["ResearchGate", m.researchgate_url],
    ["LinkedIn", m.linkedin_url],
    ["ORCID", m.orcid ? `https://orcid.org/${m.orcid}` : ""],
  ].filter(([, url]) => url);

  return (
    <div className="grid gap-10 md:grid-cols-[18rem_1fr]">
      <aside className="flex flex-col gap-5">
        <Avatar className="size-32">
          {m.photo && <AvatarImage src={mediaUrl(m.photo)} alt={`${m.prenom} ${m.nom}`} />}
          <AvatarFallback className="font-display bg-wash text-3xl font-medium text-brand-ink">
            {initials(m.prenom, m.nom)}
          </AvatarFallback>
        </Avatar>
        <div>
          <h1 className="text-2xl font-semibold">
            {m.prenom} {m.nom.toUpperCase()}
          </h1>
          <p className="text-muted-foreground">{m.grade_label || m.categorie_label}</p>
          {m.est_directeur && <Badge className="mt-2">{r.director}</Badge>}
        </div>
        {m.specialite && <p className="text-sm">{m.specialite}</p>}
        <div className="flex flex-wrap gap-1.5">
          {m.axes.map((a) => (
            <Badge key={a.id} variant="secondary" className="h-auto whitespace-normal text-left">
              {a.intitule}
            </Badge>
          ))}
        </div>
        <section aria-label={r.contact} className="flex flex-col gap-2 text-sm">
          {m.email && (
            <a href={`mailto:${m.email}`} className="flex items-center gap-2 hover:underline">
              <Mail className="size-4 text-muted-foreground" /> {m.email}
            </a>
          )}
          {m.telephone && (
            <p className="flex items-center gap-2"><Phone className="size-4 text-muted-foreground" /> {m.telephone}</p>
          )}
          {m.bureau && (
            <p className="flex items-center gap-2"><MapPin className="size-4 text-muted-foreground" /> {r.office} {m.bureau}</p>
          )}
        </section>
        {m.coauteurs.length > 0 && (
          <section aria-labelledby="coauthors-title" className="text-sm">
            <h2 id="coauthors-title" className="field-label border-b border-rule pb-1.5 text-muted-foreground">{r.coauthors}</h2>
            <ul>
              {m.coauteurs.map(({ membre: c, nombre }) => (
                <li key={c.id} className="border-b border-rule py-1.5">
                  <Link href={`/chercheurs/${c.slug}`} className="font-bold hover:underline">
                    {c.prenom} {c.nom.toUpperCase()}
                  </Link>
                  <span className="block text-xs text-muted-foreground">{r.coauthorsCount(nombre)}</span>
                </li>
              ))}
            </ul>
          </section>
        )}
        {links.length > 0 && (
          <section aria-label={r.links} className="flex flex-col gap-1.5 text-sm">
            {links.map(([label, url]) => (
              <a key={label} href={url} target="_blank" rel="noreferrer" className="flex items-center gap-2 text-brand-ink hover:underline">
                <ExternalLink className="size-4" /> {label}
              </a>
            ))}
          </section>
        )}
      </aside>

      {(() => {
        const nPubs = pubs.data?.count ?? 0;
        const nSup = m.encadrements.length + m.inscriptions.length;
        // Open on the first tab that has something to show.
        const first = nPubs ? "publications" : nSup ? "encadrements" : m.biographie ? "profil" : "publications";
        return (
          <UrlTabs defaultValue={first} values={["publications", "encadrements", "profil"]}>
            <TabsList>
              <TabsTrigger value="publications">{r.tabs.publications} ({nPubs})</TabsTrigger>
              <TabsTrigger value="encadrements">{r.tabs.supervision} ({nSup})</TabsTrigger>
              {m.biographie && <TabsTrigger value="profil">{r.tabs.about}</TabsTrigger>}
            </TabsList>
            <TabsContent value="publications" className="divide-y">
              {pubs.data?.results.length ? (
                pubs.data.results.map((p) => <PublicationItem key={p.id} pub={p} />)
              ) : (
                <p className="py-8 text-muted-foreground">{r.noPublications}</p>
              )}
            </TabsContent>
            <TabsContent value="encadrements">
              <Supervision m={m} />
            </TabsContent>
            {m.biographie && (
              <TabsContent value="profil" className="max-w-measure py-4 leading-relaxed">
                {m.biographie}
              </TabsContent>
            )}
          </UrlTabs>
        );
      })()}
    </div>
  );
}

function Supervision({ m }: { m: MembreDetail }) {
  const r = t.public.researchers;
  const own = m.inscriptions;
  const groups = [
    [r.thesis, m.encadrements.filter((e) => e.type === "THESE")],
    [r.master, m.encadrements.filter((e) => e.type === "MASTERE")],
  ] as const;
  if (!m.encadrements.length && !own.length) {
    return <p className="py-8 text-muted-foreground">{r.noSupervision}</p>;
  }
  return (
    <div className="flex flex-col gap-6 py-4">
      {own.map((e) => (
        <div key={e.id} className="border-b border-rule py-4">
          <p className="font-medium">{e.sujet}</p>
          <p className="mt-1 text-sm text-muted-foreground">
            {r.supervisedBy}{" "}
            {e.encadrants.map((s, i) => (
              <span key={s.id}>
                {i > 0 && ", "}
                <Link href={`/chercheurs/${s.slug}`} className="text-foreground hover:underline">
                  {s.prenom} {s.nom}
                </Link>
              </span>
            ))}{" "}
            · {r.since} {e.annee_premiere_inscription}
          </p>
        </div>
      ))}
      {groups.map(([label, items]) =>
        items.length ? (
          <section key={label}>
            <h2 className="text-lg font-semibold">{label}</h2>
            <ul className="mt-2 divide-y">
              {items.map((e) => (
                <li key={e.id} className="py-3">
                  <Link href={`/chercheurs/${e.etudiant.slug}`} className="font-medium hover:underline">
                    {e.etudiant.prenom} {e.etudiant.nom}
                  </Link>
                  <p className="text-sm text-muted-foreground">
                    {e.sujet} · {e.annee_premiere_inscription}
                    {e.statut === "SOUTENU" && " · soutenu"}
                  </p>
                </li>
              ))}
            </ul>
          </section>
        ) : null,
      )}
    </div>
  );
}
