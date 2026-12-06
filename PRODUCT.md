# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users
- **Outside visitors** (students, partner institutions, evaluators, other researchers): judge the lab, browse its members, research axes and publications, search its documents.
- **Lab members** (enseignants-chercheurs, doctorants, mastériens): maintain their profile and publications, upload documents, fill their annual activity records.
- **Admins and the director (super-admin)**: validate content, run the annual report campaign, manage accounts and settings.
Public site and back-office (`/espace`) matter equally.

## Product Purpose
The website and working platform of LIMTIC (Laboratoire de recherche en Informatique, Modélisation et Traitement de l'Information et de la Connaissance), ISI, Université de Tunis El Manar. It presents the lab, produces the annual activity report from validated records, and offers a full-text and semantic search engine over the lab's documents. Success: an evaluator trusts the lab from its site; members keep data current without friction; the annual report is generated, not retyped.

## Positioning
A serious academic research institution. Credibility comes from facts: people, publications, rankings (Q1–Q4, CORE), theses, documents. No marketing tone.

## Operating Context
French UI and data. Annual campaign rhythm (PREPARATION → SAISIE_OUVERTE → REVUE → CLOTUREE). Documents in French, English, some Arabic. University project built to the "Cahier des charges LIMTIC v3.0".

## Capabilities and Constraints
- Next.js 16 + Tailwind 4 tokens + shadcn/ui (Base UI); light and dark mode both required; UI strings in `frontend/messages/fr`.
- Search: lexical, semantic, hybrid modes; four visibility levels; "Pourquoi ce résultat ?".
- Back-office is an operate surface: tables, forms, workflows.

## Brand Commitments
- Official LIMTIC logo: leaf/lime green pixel squares and a "door" mark beside a black geometric lowercase wordmark "limtic", on white. The lab's colours are this green and black. (User-supplied, binding.)

## Evidence on Hand
- Demo data only (fake members, generated PDFs). Real member data and the professor's documents must never enter the repo. No real photos of the lab are in the repo; do not fabricate them.

## Product Principles
1. Facts first: people, publications and documents carry the credibility.
2. Findability: every public list is filterable; search is central.
3. Confidentiality is visible: never expose CIN or non-public documents.
4. The back-office is a calm tool for an annual, deadline-driven job.
