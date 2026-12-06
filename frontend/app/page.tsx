import Link from "next/link";
import { ArrowRight, Rss, Search } from "lucide-react";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { RankBadge } from "@/components/site/rank-badge";
import { SectionHead } from "@/components/site/section-head";
import { api } from "@/lib/api/server";
import { initials, mediaUrl } from "@/lib/media";
import { t } from "@/messages/fr";

const dateFmt = new Intl.DateTimeFormat("fr-FR", { dateStyle: "long", timeZone: "Africa/Tunis" });
const dayFmt = new Intl.DateTimeFormat("fr-FR", { day: "2-digit", timeZone: "Africa/Tunis" });
const monthFmt = new Intl.DateTimeFormat("fr-FR", { month: "short", year: "numeric", timeZone: "Africa/Tunis" });
const shortFmt = new Intl.DateTimeFormat("fr-FR", { day: "2-digit", month: "2-digit", year: "numeric" });

/** Plain-text excerpt of the director's word (stored as sanitised HTML). */
function excerpt(html: string, max = 320) {
  const text = html.replace(/<[^>]+>/g, " ").replace(/\s+/g, " ").trim();
  return text.length > max ? `${text.slice(0, max).replace(/\s+\S*$/, "")}…` : text;
}

export default async function HomePage() {
  const [stats, feed, events, axes, director] = await Promise.all([
    api.GET("/api/stats/"),
    api.GET("/api/actualites/"),
    api.GET("/api/evenements/", {
      params: { query: { a_venir: true, ordering: "date_debut", page_size: 4 } },
    }),
    api.GET("/api/axes/"),
    api.GET("/api/directeur/"),
  ]);
  const h = t.public.home;
  const s = stats.data;
  const counters = s
    ? ([
        [s.chercheurs, h.holdingsItems.chercheurs, "/chercheurs?categorie=ENSEIGNANT_CHERCHEUR"],
        [s.doctorants, h.holdingsItems.doctorants, "/chercheurs?categorie=DOCTORANT"],
        [s.publications, h.holdingsItems.publications, "/publications"],
        [s.projets_en_cours, h.holdingsItems.projets, "/axes"],
        [s.axes, h.holdingsItems.axes, "/axes"],
      ] as const)
    : [];
  const [next, ...later] = events.data?.results ?? [];
  const d = director.data;

  return (
    <div className="flex flex-col gap-14">
      {/* Hero: who we are, the catalogue query, and the next date in the agenda. */}
      <div className="grid gap-10 lg:grid-cols-[1fr_18rem] lg:gap-12">
        <div className="min-w-0">
          <h1 className="font-display max-w-3xl text-3xl leading-tight font-medium md:text-[2.75rem]">
            {h.title}
          </h1>
          <p className="mt-4 max-w-[65ch] text-lg text-muted-foreground">{h.intro}</p>

          <form action="/recherche" role="search" className="mt-8 flex h-16 items-stretch border-2 border-foreground">
            <label
              htmlFor="home-q"
              className="field-label flex items-center bg-brand px-3 text-xs text-on-brand sm:px-4"
            >
              <Search aria-hidden className="size-5 sm:hidden" />
              <span className="max-sm:sr-only">{h.query}</span>
            </label>
            <input
              id="home-q"
              name="q"
              type="search"
              placeholder={h.queryPlaceholder}
              className="min-w-0 flex-1 bg-transparent px-3 text-base outline-none sm:px-5 sm:text-lg placeholder:text-muted-foreground focus-visible:bg-wash"
            />
            <button
              type="submit"
              aria-label={h.querySubmit}
              className="grid w-14 place-items-center border-l-2 border-foreground bg-foreground text-background hover:bg-brand hover:text-on-brand focus-visible:bg-brand focus-visible:text-on-brand focus-visible:outline-none sm:w-16"
            >
              <ArrowRight aria-hidden className="size-6" />
            </button>
          </form>
          <p className="mt-2.5 text-sm text-muted-foreground">
            {h.queryHint}{" "}
            <code className="font-mono text-[0.8125rem]">{h.queryExample}</code>
          </p>
        </div>

        <section aria-labelledby="next-title" className="self-start border-t-[3px] border-brand bg-wash p-5">
          <h2 id="next-title" className="field-label text-muted-foreground">{h.next}</h2>
          {next ? (
            <Link href={`/evenements/${next.slug}`} className="group mt-4 grid grid-cols-[auto_1fr] gap-x-4">
              <span className="font-display row-span-3 text-5xl leading-none font-medium tabular-nums">
                {dayFmt.format(new Date(next.date_debut))}
              </span>
              <span className="cote">{monthFmt.format(new Date(next.date_debut))}</span>
              <span className="mt-2 font-bold leading-snug group-hover:underline">{next.titre}</span>
              <span className="mt-1 text-sm text-muted-foreground">
                {next.type_label}
                {next.lieu && ` · ${next.lieu}`}
              </span>
            </Link>
          ) : (
            <p className="mt-3 text-sm text-muted-foreground">{h.nextNone}</p>
          )}
        </section>
      </div>

      {/* Holdings counters: the quick access to each section (§3.1). */}
      <nav aria-label={h.holdings} className="grid grid-cols-2 border-y-2 border-foreground sm:grid-cols-3 lg:grid-cols-5">
        {counters.map(([n, label, href], i) => (
          <Link
            key={label}
            href={href}
            className={`group flex flex-col gap-1 px-4 py-5 hover:bg-wash ${i > 0 ? "lg:border-l lg:border-rule" : ""}`}
          >
            <span className="font-display text-4xl font-medium tabular-nums">{n}</span>
            <span className="field-label text-muted-foreground group-hover:text-foreground">{label}</span>
          </Link>
        ))}
      </nav>
      <p className="-mt-12 text-right text-sm">
        <Link href="/statistiques" className="text-brand-ink hover:underline">{t.public.stats.link}</Link>
      </p>

      <div className="grid gap-12 md:grid-cols-[1fr_16rem] lg:grid-cols-[1fr_18rem]">
        <section aria-labelledby="feed-title" className="min-w-0">
          <SectionHead
            id="feed-title"
            title={h.feed}
            aside={
              <span className="flex gap-4 text-sm">
                {/* Plain <a>: an API route, not a Next page. */}
                <a href="/api/actualites/rss/" className="inline-flex items-center gap-1 text-brand-ink hover:underline">
                  <Rss aria-hidden className="size-3.5" /> {h.rssShort}
                </a>
                <Link href="/publications" className="text-brand-ink hover:underline">
                  {t.common.actions.seeAll}
                </Link>
              </span>
            }
          />
          {feed.data?.length ? (
            <ol>
              {feed.data.map((item, i) => (
                <li key={`${item.type}-${item.url}-${i}`} className="grid gap-x-6 gap-y-1 border-b border-rule py-4 sm:grid-cols-[8rem_1fr_auto]">
                  <p className="flex items-baseline gap-3 sm:block">
                    <span className="cote sm:block">{shortFmt.format(new Date(item.date))}</span>
                    <span className="field-label text-muted-foreground">{h.feedKinds[item.type] ?? item.type}</span>
                  </p>
                  <div className="min-w-0">
                    <Link href={item.url} className="font-bold leading-snug hover:underline">{item.titre}</Link>
                    {item.detail && <p className="mt-1 text-sm text-muted-foreground">{item.detail}</p>}
                  </div>
                  <div className="sm:self-start">{item.rang && <RankBadge rank={item.rang} />}</div>
                </li>
              ))}
            </ol>
          ) : (
            <p className="py-4 text-sm text-muted-foreground">{h.feedEmpty}</p>
          )}
        </section>

        <aside className="flex flex-col gap-10">
          <section aria-labelledby="agenda-title">
            <SideHead id="agenda-title" title={h.upcomingEvents} href="/evenements" />
            <ul className="mt-3 border-t border-rule">
              {later.length ? (
                later.map((e) => (
                  <li key={e.id} className="border-b border-rule">
                    <Link href={`/evenements/${e.slug}`} className="group block py-3 hover:bg-wash">
                      <span className="cote block">{dateFmt.format(new Date(e.date_debut))}</span>
                      <span className="mt-1 block text-sm font-bold group-hover:underline">{e.titre}</span>
                      <span className="mt-0.5 block text-xs text-muted-foreground">
                        {e.type_label}
                        {e.lieu && ` · ${e.lieu}`}
                      </span>
                    </Link>
                  </li>
                ))
              ) : (
                <li className="border-b border-rule py-3 text-sm text-muted-foreground">{h.noEvents}</li>
              )}
            </ul>
          </section>

          <section aria-labelledby="axes-title">
            <SideHead id="axes-title" title={h.axes} href="/axes" />
            <ol className="mt-3 border-t border-rule">
              {axes.data?.map((axe, i) => (
                <li key={axe.id} className="border-b border-rule">
                  <Link href={`/axes/${axe.slug}`} className="group grid grid-cols-[3.25rem_1fr] py-3 hover:bg-wash">
                    <span className="cote">AX·{String(i + 1).padStart(2, "0")}</span>
                    <span className="min-w-0">
                      <span className="block text-sm font-bold group-hover:underline">{axe.intitule}</span>
                      <span className="mt-0.5 block text-xs text-muted-foreground">{h.members(axe.nb_membres)}</span>
                    </span>
                  </Link>
                </li>
              ))}
            </ol>
          </section>
        </aside>
      </div>

      {d && (d.mot_du_directeur || d.biographie) && (
        <section aria-labelledby="director-title" className="grid gap-6 border-t-2 border-foreground pt-8 sm:grid-cols-[8rem_1fr]">
          <Avatar className="size-32">
            {d.photo && <AvatarImage src={mediaUrl(d.photo)} alt="" />}
            <AvatarFallback className="font-display bg-wash text-3xl font-medium text-brand-ink">{initials(d.prenom, d.nom)}</AvatarFallback>
          </Avatar>
          <div className="min-w-0">
            <h2 id="director-title" className="field-label text-muted-foreground">{h.director}</h2>
            <p className="mt-3 max-w-[70ch] text-lg leading-relaxed">{excerpt(d.mot_du_directeur || d.biographie || "")}</p>
            <p className="mt-3 text-sm">
              <span className="font-bold">{d.prenom} {d.nom.toUpperCase()}</span>
              <span className="text-muted-foreground"> · {d.grade_label}</span>
            </p>
            <Link href="/directeur" className="mt-3 inline-block text-sm text-brand-ink hover:underline">{h.readMore}</Link>
          </div>
        </section>
      )}
    </div>
  );
}

/** Small-caps heading for the sidebar lists, with a "see all" link. */
function SideHead({ id, title, href }: { id: string; title: string; href: string }) {
  return (
    <div className="flex items-baseline justify-between gap-3">
      <h2 id={id} className="field-label text-muted-foreground">{title}</h2>
      <Link href={href} className="text-xs text-brand-ink hover:underline">{t.common.actions.seeAll}</Link>
    </div>
  );
}
