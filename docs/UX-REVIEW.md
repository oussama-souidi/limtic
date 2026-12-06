# LIMTIC — UX walkthrough review (2026-12-06)

Walkthrough of the running stack (`http://localhost`) at 1920×1080, light and dark mode, as four actors: visitor, member (`MEMBRE`), researcher (`CHERCHEUR`, `chercheur@limtic.local`) and admin (`ADMIN` and `SUPER_ADMIN`). Method: impeccable `critique` (heuristics, personas, detector), with the ui-ux-pro-max, accessibility-engineering and frontend-ui-engineering checklists. Nothing in the code was changed.

Two demo accounts were created in the dev database for this review: `admin2@limtic.local` (ADMIN) and `membre@limtic.local` (MEMBRE). Both use the `SEED_PASSWORD` value from `.env`. A 2FA secret was generated (not activated) on `admin2` while testing the setup screen.

Priorities: **P0** blocks a task · **P1** causes real difficulty, fix before delivery · **P2** annoyance with a workaround · **P3** polish.

## Fix status (2026-12-06, same day)

Everything below is implemented in the working tree; nothing is committed. Re-score after the fixes: 29/40 (was 20/40) — a self-assessment by the same agent, so worth a fresh look. Backend: 134 tests pass (7 new). Frontend: lint, typecheck and build pass. Search metrics are unchanged (hybrid nDCG@10 0.929, P@10 0.114).

| Done | Items |
|---|---|
| Cross-cutting | X1 (wide `/espace` shell via `--shell` + `data-shell="wide"`), X2, X3 (per-route titles), X4, X5 (2px focus ring), X6 (French 404), X7 (`noValidate` on inline-error forms, French file picker with preview, `rows` honoured), X8 (`UrlTabs`, `?onglet=`), X9 (grouped sidebar, distinct icons, pending counts), X10 (password change for every role), X11 (`max-w-measure`, `text-wrap: pretty`) |
| Visitor | V1 (nav “Membres”, counter “enseignants-chercheurs”), V2 (feed: two documents max, authors and year), V3 (agenda includes the next event, “Explorer” block), V4 (footer + home links, nav tab lights up for sub-pages), V5 (grouped by category, director first, filters apply on change, neutral student label, pager fix), V6, V7 (`/publications/[id]` page, BibTeX of one record), V8 (weak meaning-only hits listed after word matches under “Résultats apparentés”, single-value facets hidden, experts after the first results), V9 (back to results, visibility stamp, no tab for one abstract, plural), V10 (Enter sends, staged progress with seconds, prompt keeps technical terms), V11 (year under every bar, quartiles and CORE split, zero rows hidden, labels wrap), V12 (message box height) |
| Member | M1 (access explained, link to search, profile/security reachable), M2 (“Interne” stamp in results and on the document page) |
| Researcher | R1 (personal dashboard: to-do, own counts, campaign banner), R2 (read-only view with reason and “La corriger”, new `corriger` action), R3 (rank as select by type, “Enregistrer le brouillon / et soumettre”), R4 (existing venue reused, new venue created on save), R5 (sticky save, unsaved warning, situation block, campaign year), R6 (“Mon profil”), R7 (plain fiche names, deadline, empty states), R8 (own documents by default, one label), R9 |
| Admin | A1 (ADMIN invites researchers/members; “Créer son compte” from members, member page and completeness), A2 (one queue across publications/documents/fiches, no sign-in noise, French action labels, campaign card), A3 (submitter + date, save-and-validate, delete moved to the form footer, bulk validation, tab counts), A4 (stepper, linked checks with plain labels, French numbers, locked-section reason), A5 (“Créer la campagne {année}”, one active campaign enforced by the API), A6 (status filter, sort, e-mail column, conditional grade and director fields), A7, A8 (French labels, action/date filters, hide sign-ins), A9 (QR code, cancel, 8 one-time recovery codes), A10 (only differing values, renamed), A11 (unused colour field removed) |

Found and fixed while fixing (security): an account with no linked member record matched every publication with an external author (`auteurs__membre=None`), and every unsupervised thesis (`encadrants=None`). Researchers without a record could list and edit them. `own_publications_q` now adds the author clause only when a record exists; a test covers both roles. “La corriger” is refused while the year's campaign is in review or closed.

Left as is, on purpose:
- Snippet repetition on `/recherche` comes from the demo PDFs themselves (generated text repeats sentences).
- Events admin still uses native file inputs (they follow the browser's language).
- Published documents stay locked for non-admin authors; corrections go through an admin.
- The contact map was not re-checked (third-party frame).

---

## 1. Cross-cutting (one fix, many screens)

| # | P | Where | Observed | Change |
|---|---|---|---|---|
| X1 | P1 | `frontend/app/layout.tsx:50`, `components/site/header.tsx:14,51`, `footer.tsx:8` (`max-w-6xl`) | The whole site, back-office included, is capped at 1152 px. At 1920 px, ~770 px of the screen is empty, while `/espace/documents` needs a horizontal scrollbar (table 980 px in an 848 px box; the *Déposé le* and *Actions* columns are cut off). The PDF verifier gets a ~430 px viewer. The campaign tabs wrap onto two lines. | Keep `max-w-6xl` for public reading pages. Give `/espace` its own wider shell (e.g. `max-w-[1600px]` or full width minus the sidebar). Tables and the verifier are the main beneficiaries. |
| X2 | P2 | `components/ui/tabs.tsx:31` (`overflow-x-auto` on the tab list) | Every tab strip shows a tiny vertical scrollbar with up/down arrows at its right end (scrollHeight 40 > clientHeight 35). Seen on the researcher profile, document abstract, *Mes publications*, *Mes fiches d'activité*, the report campaign. | Use `overflow-x-auto overflow-y-hidden` (or pad the list so the active tab's border fits). |
| X3 | P2 | `/espace/*`, `/connexion` | Every back-office page and the login page have the tab title `LIMTIC — ISI`. With several tabs open, an admin cannot tell them apart; the browser history is useless. | Set a per-page `title` (“Publications · Espace · LIMTIC”). |
| X4 | P2 | `components/site/publication-item.tsx:40`, `components/documents/facets.tsx:27`, `components/documents/result-item.tsx:17`, `app/evenements/page.tsx:24` (detector) | `h1` followed directly by `h3` (no `h2`) on `/publications`, `/recherche`, `/evenements`. Screen-reader heading navigation skips a level. | Add a visually hidden `h2` (“Résultats”, “Filtres”) or move the items to `h2`. |
| X5 | P1 | Global focus style | Keyboard focus on nav links is a 0.8 px outline at 50 % alpha dark green: barely visible, likely below the 3:1 non-text contrast. The skip link works and is visible. | A 2 px solid `ring` in `foreground` (or `brand-ink`) with offset, on every interactive element. |
| X6 | P2 | No `app/not-found.tsx` | Unknown URLs show the default Next.js page: “404 — This page could not be found.” in English. | Add a French `not-found.tsx` in the site's style, with links to search and home. |
| X7 | P2 | All forms using `required` | The browser's own bubble fires before the zod inline errors, so the designed error messages never show on an empty submit. File inputs are the unstyled native control, with no preview of the current photo. | `noValidate` on forms that have zod validation. A styled file picker showing the current image. |
| X8 | P2 | Tabs in profile, report campaign, verifier | Tab state isn't in the URL. Reloading or sharing `/espace/rapports/2025` always lands on the first tab; *Retour* loses your place. | `?onglet=…` search param. |
| X9 | P2 | `components/espace/nav-a.ts`, `nav-b.ts` | Admin sidebar: 13 items in one flat list, three of them with the same `FileText` icon (Rapport, Documents, Mes fiches). Documents / Événements / Messages sit after Paramètres. | Group: *Mon espace* (tableau de bord, ma fiche, publications, encadrements) · *Laboratoire* (membres, axes, documents, événements, messages) · *Campagne* (rapport) · *Administration* (comptes, journal, paramètres). Distinct icons. Unread count on Messages, pending count on Publications/Documents. |
| X10 | P1 | Whole back-office | **No way to change one's password** for any role (only *Mot de passe oublié* from the login page). | A *Sécurité* block on the profile page: change password + 2FA, available to every role including MEMBRE. |
| X11 | P3 | Detector: `app/page.tsx:53`, `:209` | `max-w-[65ch]` / `[70ch]` measure 91–105 characters per line with this font (its `ch` is narrow). | ~55ch, or a rem width. `text-wrap: pretty` for the stragglers. |

---

## 2. Visitor (public site)

**What works:** a strong, specific identity (catalogue records, call numbers, rank stamps) that reads as a lab, not a template. Search is fast (52 ms) with facets, operators, “Pourquoi ce résultat ?” and similar documents. Light and dark both hold up. The cited Q&A is a real differentiator.

| # | P | Where | Observed | Change |
|---|---|---|---|---|
| V1 | P1 | Home counters vs `/chercheurs` | Home says **12 chercheurs**; the nav item *Chercheurs* opens “Membres du laboratoire — 29 membres”. An evaluator sees two different numbers for the same word. | One term. Either rename the nav to *Membres*, or label the counter “12 enseignants-chercheurs”. |
| V2 | P1 | Home *Fil d'actualités* | The feed is dominated by four “Document — Article de journal ou de conférence” rows, all dated 06/12/2026 (the upload/reprocessing date), with no authors. The real news (soutenances, ranked publications) is pushed down. Dates mix upload, validation and defence dates; *On Metaheuristics…* shows 28/11/2026 but year 2025. | Feed only “events” (publication validated, thesis defended, event announced). Show authors. Don't use upload timestamps as news dates. |
| V3 | P2 | Home right column | The *Agenda* block omits the 26 Dec event (it's in the hero card) so it lists one item; under the axes block the right column ends half-way down the page. | Agenda = next 3 events including the hero one; or move the director's word into the right column. |
| V4 | P2 | `/statistiques`, `/questions`, `/thematiques` | Three useful pages are not in the nav; on them, no nav tab is active. `/thematiques` overlaps `/axes` (same four axes, different counts: 15 members vs “2 documents”). | Add *Statistiques* to the nav or footer; link Q&A from the search page (it is) and the home; merge Thématiques into each axis page. |
| V5 | P2 | `/chercheurs` | 29 people sorted alphabetically, no grouping; the director and professors are mixed with master's students. Visible call numbers (`LIM·EN·010`) mean nothing to a visitor. Filters only apply after clicking *Filtrer*. Grammatical gender ignored (“Maryse Grégoire — DOCTORANT”). Page 1 has a *Précédent* link to `?page=0`. | Group by category (Enseignants-chercheurs, Doctorants…), director first. Auto-submit filters on change (keep the button for no-JS). Feminine labels from the member's civility. Disable *Précédent* on page 1. |
| V6 | P2 | `/chercheurs/[slug]` | The *Publications (0)* tab opens first even when empty; *Encadrements* has no count; the biography (*Profil*) is last. | Open on the first non-empty tab; counts on all tabs; bio first. |
| V7 | P2 | `/publications` | Titles link straight out to `doi.org`, so there is no publication page on the site. The year filter offers 2026, which has no publication. Sort “Plus récentes” starts at 2025. | A publication detail page (abstract, authors linked, venue rank, citation, export). Year options from data. |
| V8 | P1 | `/recherche?q=segmentation` (hybrid mode) | Of 5 results, 3 are unrelated (Gaussian splatting, text summarization, multimedia indexing) and pull Marie Riou and Christine Vallée into *Chercheurs proches* through an unrelated document. Snippets repeat the same sentence twice and show header boilerplate (authors, affiliation, DOI). The *Type* facet has one value. The experts box pushes the first result to ~780 px. | Raise the semantic threshold in hybrid mode or label semantic-only hits “Résultats apparentés” below exact ones. De-duplicate snippet sentences; skip the title block. Hide single-value facets. Move experts to the right column or below the first 3 results. |
| V9 | P2 | `/documents/[id]` | Authors are plain text (not linked to profiles). No way back to the result list. A one-language abstract still gets a tab strip. “1 pages”. | Link member authors; *← Résultats* when coming from search; no tabs for one language; plural. |
| V10 | P1 | `/questions` | Enter inserts a newline instead of submitting (only the arrow button works). The answer takes ~10 s with a single text line as feedback. The 1.5B model wrote “images de **magnétophotos** de cerveau (MRI)” in a cited answer. | Enter submits, Shift+Enter for newline. A progress state (passages found → drafting). Keep the “vérifier dans les sources” note prominent; consider showing passages first and the drafted answer second. |
| V11 | P3 | `/statistiques` | The per-year charts label only 2017 and 2026, so a bar can't be read without *Voir les chiffres*. Quartiles and CORE ranks share one chart with five zero rows. Axis names are truncated. | Year under every bar; split Q1–Q4 and CORE; hide zero rows or grey them; wrap axis names. |
| V12 | P3 | `/contact` | The message textarea is 2 lines high. The OSM map rendered blank in the review browser (third-party frame — **unverified**, check in a normal browser). | 6–8 rows. A static fallback (address + “Ouvrir la carte”) if the frame fails. |

---

## 3. Member (`MEMBRE`)

| # | P | Where | Observed | Change |
|---|---|---|---|---|
| M1 | P1 | `/espace` | A member's whole space is a dashboard of lab-wide counts, an empty *Mes brouillons* block (a member can't create anything) and events. Nothing tells them what the account gives them: access to **internal** documents in search. | Say it: “Votre compte donne accès aux documents internes” with a link to `/recherche`. Remove *Mes brouillons* for this role. Add profile/security (X10). |
| M2 | P2 | Search, document pages | Internal documents look identical to public ones once logged in. | An *Interne* stamp on results and document pages, so members know not to share them. |

---

## 4. Researcher (`CHERCHEUR`)

| # | P | Where | Observed | Change |
|---|---|---|---|---|
| R1 | P1 | `/espace` dashboard | Same lab-wide counts as everyone. Nothing personal: no “2 publications en attente”, no campaign deadline, no documents awaiting checks, no theses supervised. | Personal dashboard: my items by status, the open campaign with its deadline and what is missing from me, my documents needing attention. |
| R2 | P1 | `/espace/publications/[id]` when validated | The page is titled *Modifier la publication* but every field is locked, with no explanation; selects and author arrows still look active while the inputs are greyed. No way to request a correction. | Read-only view titled with the publication, a banner “Validée le … par … — demander une correction” (reopens as draft or messages an admin). Consistent disabled styling. |
| R3 | P1 | New publication | Long single-page form (~20 fields). *Classement* is free text (“Q1–Q4 ou A*, A, B, C”), *Citations* is manual. After saving there is a second, separate step to *Soumettre*, not visible on the create form. | Rank as a select that depends on type (quartile for journals, CORE for conferences). Group optional fields under “Détails”. Show the workflow on the form: “Enregistrer le brouillon” and “Enregistrer et soumettre”. |
| R4 | P1 | DOI import | Import works (Crossref filled title, authors, volume, pages). But the venue lands in the “add a new venue” box while the venue select stays on “—”, so the required field fails unless you notice the *Nouveau* button. Authors are never matched to lab members. No summary of what was filled. | Auto-select an existing venue by name/ISSN, else create it on save. Match authors to members by name. A short “7 champs remplis depuis Crossref” notice with the filled fields highlighted. |
| R5 | P2 | `/espace/profil` (*Ma fiche*) | The save button is only at the top right; the 2FA block below the form makes it easy to scroll away and lose edits. Grade, category and axes (set by admins) aren't shown at all. The header button “Fiche d'activité 2026” sits beside “Enregistrer” while the open campaign is 2025. | Sticky save bar or a second save at the bottom; unsaved-changes warning. Read-only “Situation” block. Campaign year from the open campaign. |
| R6 | P2 | Naming | *Ma fiche* (profile) vs *Mes fiches d'activité* (campaign records) vs the profile's “Fiche d'activité” download. | *Mon profil* · *Campagne {année}* · “Télécharger ma fiche d'activité”. |
| R7 | P2 | `/espace/mes-fiches` | Form codes as tab names (“F10 — Brevets”, “F11 — Obtentions végétales”, “F17 — Projets”); no campaign status or deadline; “Aucun résultat.” as the empty state. | Plain names first, code second; show “Saisie ouverte jusqu'au …”; empty state that says what to enter and why it matters. |
| R8 | P2 | `/espace/documents` | All lab documents are listed by default; *Mes dépôts uniquement* is off. The upload type select says *Article* but the list says *Article de journal ou de conférence*. One type is applied to all 20 files of a batch. *Voir* sends the researcher to the public page, where an author can't fix extracted metadata of their own document and the page doesn't show its visibility (e.g. *Privé / embargo*). | Default to “Mes documents”. One label set. Type per file after drop. A visibility stamp on the document page; let authors (not only uploaders) correct metadata through the verifier. |
| R9 | P3 | `/espace/encadrements` | Empty table with “Aucun résultat.” and no explanation. | “Aucun encadrement enregistré — ajoutez vos thèses et mémoires encadrés.” + button. |

---

## 5. Admin (`ADMIN`, `SUPER_ADMIN`)

| # | P | Where | Observed | Change |
|---|---|---|---|---|
| A1 | P1 | Onboarding | Creating a member doesn't create a login; accounts are a separate page reserved to SUPER_ADMIN. A plain ADMIN who opens `/espace/comptes` gets the page shell, an *Inviter* button and “Une erreur est survenue. Réessayez plus tard.” In the campaign *Complétude* tab, 11 of 12 researchers have *Compte: Non* and there is no action to invite them. | Decide who onboards. Either let ADMIN invite researchers, or hide the route and say “réservé au super-administrateur”. Add “Inviter” on the member form and on each *Compte: Non* row. |
| A2 | P1 | `/espace` (admin dashboard) | *À valider* lists the submitter's e-mail, not the authors, and only publications (no documents *À vérifier*, no campaign records). *Dernières modifications* is mostly `LOGIN` / `DOWNLOAD` rows in raw English codes, each e-mail shown twice. No campaign status. | One “À traiter” queue across publications, documents and fiches with counts and links. Hide logins/downloads from the dashboard feed (keep them in the journal). Campaign card with stage and completeness. |
| A3 | P1 | Validation (`/espace/publications/[id]`) | *Supprimer* sits right next to *Valider* in the header. The reject reason box is at the top of the form. It isn't clear whether *Valider* also saves edits made below, or whether *Enregistrer* must come first. No submitter or submission date. No bulk validation in the list. | Put *Supprimer* in a “…” menu with confirmation. One decision bar (Valider · Rejeter with reason · Enregistrer) that saves first. Show who submitted and when. Checkbox bulk-validate in the *À valider* tab. |
| A4 | P1 | `/espace/rapports/[annee]` | Blockers are not linked to where you fix them (“EN_COURS — 2 enregistrement(s)… encore en brouillon ou soumis” doesn't say which). Raw codes `EN_COURS`, `F2`, `F13`. No stepper for PREPARATION → SAISIE_OUVERTE → REVUE → CLOTUREE and no deadline. Amounts as `22000.000`. As ADMIN, the F1/F2/F18 sections are greyed with no reason, while *Enregistrer* and the model buttons stay visible. | Each check links to the records. Plain labels. A stage stepper with the next action and its consequence. French number formatting. Explain locked sections (“modifiable par le super-administrateur” / “en phase de préparation”). |
| A5 | P2 | `/espace/rapports` | “Ouvrir une campagne” next to a year input pre-filled with 2026 while 2025 is in *Saisie ouverte*. It creates a campaign in *Préparation*, it doesn't open entry; nothing in the API stops two campaigns being in *Saisie ouverte* at once, and researchers see a single “Campagne 2025”. | Label “Créer la campagne {année}”. Block or warn when another campaign is open. Show stage and deadline in the list. |
| A6 | P2 | `/espace/membres` | No column sort, one filter, no axis or e-mail column, status as raw `ACTIF`. Form: *Grade* shown for doctoral and master's students; *Mot du directeur* shown for every member. | Sortable columns, filters by category/axis/status. Show grade only for staff categories and the director's word only when *Directeur* is ticked. |
| A7 | P2 | Admin without a member record | *Ma fiche*, *Publications*, *Encadrements* are shown to the super-admin, and *Ma fiche* says “Contactez un administrateur” — to an administrator. | Hide personal items when no member record is linked, or offer “Lier à une fiche membre”. |
| A8 | P2 | `/espace/journal` | Raw model names (`accounts.User`, `documents.Document`) and lowercase English actions (`login`, `download`). Only free-text search. | French labels; filters by action, user, date range; logins/downloads collapsible. |
| A9 | P2 | 2FA setup | No QR code: on a desktop you must type a 32-character key into the phone app; the “open in app” link only works on the phone. No cancel button. Recovery only through the `desactiver_2fa` server command. | QR code (inline SVG, generated server-side). Cancel. One-time recovery codes. |
| A10 | P3 | Verifier: *Proposer avec le modèle local* | Takes ~10 s; shows all proposed values even when identical to current ones. The button name exposes implementation (“modèle local”). The *Auteurs (un par ligne)* label doesn't match the chip input. | Show only the differences, highlighted. “Suggérer les métadonnées”. Fix the label. |
| A11 | P3 | `/espace/parametres` | “Couleur principale” is a free hex field: an admin can break the brand and the contrast rules in DESIGN.md. | Remove it, or restrict to validated tokens. |

---

## 6. Heuristic scores (Nielsen, 0–4)

| # | Heuristic | Score | Key issue |
|---|---|---|---|
| 1 | Visibility of system status | 2 | Dashboards say nothing personal; campaign stage and deadlines hidden; Q&A waits ~10 s on one line of text. |
| 2 | Match with the real world | 2 | Codes leak: `LIM·EN·010`, `F10`, `EN_COURS`, `LOGIN`, “modèle local”; *Chercheurs* = 12 or 29. |
| 3 | User control and freedom | 2 | Locked forms without reason or exit; tab state lost on reload; *Supprimer* beside *Valider*. |
| 4 | Consistency and standards | 2 | *Article* vs *Article de journal ou de conférence*; *Ma fiche* vs *Mes fiches*; mixed disabled styling; three identical icons. |
| 5 | Error prevention | 2 | Rank as free text; venue not selected after DOI import; two open campaigns possible. |
| 6 | Recognition rather than recall | 2 | Orphan pages (stats, Q&A, thématiques); filters need a button; Enter doesn't submit the question. |
| 7 | Flexibility and efficiency | 1 | No bulk validation, no sortable tables, faint keyboard focus. |
| 8 | Aesthetic and minimalist design | 3 | Distinct catalogue identity; cramped at 1920 in the back-office. |
| 9 | Error recovery | 2 | Clear login error; generic “Une erreur est survenue” for a permission problem; English 404. |
| 10 | Help and documentation | 2 | Good operator and field hints; no contextual help for the campaign. |
| | **Total** | **20/40** | **Acceptable — significant improvements needed** |

## 7. Personas

- **Evaluator (from PRODUCT.md — judges the lab from facts):** sees 12 vs 29 “chercheurs”, a feed of upload dates, the director's profile with *Publications (0)* as its first tab, and publication titles that leave the site. Trust drops at exactly the facts the site is built on.
- **Researcher filling the campaign:** dashboard doesn't say a campaign is open or what's missing; *Ma fiche* vs *Mes fiches*; F-codes; validated items locked without explanation; no password change.
- **Alex (power admin):** 3 publications to validate means 3 page loads, no bulk action, no sort, no keyboard focus to speak of, 13-item flat sidebar.
- **Sam (keyboard / screen reader):** skip link works; focus ring nearly invisible (X5); heading levels skip (X4); the question box swallows Enter; tab strips show scrollbars that aren't focusable content.

## 8. Not checked

- axe-core could not run (ChromeDriver 158 vs installed Chromium 155), so automated a11y covers only the detector's heading check plus the manual keyboard spot-check above. No screen-reader pass.
- Phone and tablet widths (the brief was 1920×1080).
- File upload, publishing, rejecting, campaign transitions and report generation were not executed, so they wouldn't change data. Events admin was not opened.
- The blank contact map (V12) may be a review-browser limitation.
- Native control language (date format `mm/dd/yyyy`, “Choose File”) follows the browser's locale (`en-US` here), not the app.
