---
version: 1
slug: "frontend-app-layout-tsx"
primary_target: "frontend/app/layout.tsx"
related_targets: ["frontend/app/page.tsx","frontend/app/espace/layout.tsx"]
---

# LIMTIC site shell (public site + /espace)

Scope: global shell (header, footer, page headers), shared record components, home, publications, chercheurs, recherche; /espace shell inherits tokens and type. Mode: Read on the public site, Operate in /espace.
Audience: evaluators, students, partner researchers (public); lab members and admins (espace).
Job: trust the lab from facts; find a person, publication or document; members maintain records.
Constraints: French UI, logo green #95BE0D + black #010101 on white, dark green #4A6106 for green text, WCAG AA, existing behaviour and copy unchanged.

## Direction contract

THESIS: Every person, publication and document is a catalogued record — ruled fields, a call number, guide tabs in LIMTIC green that index the site. Refuses the SaaS default: rounded cards, soft shadows, pill badges, blue accent.

OWN-WORLD: White sheet, black ink, logo green as tab and stamp colour, dark green #4A6106 for green text, wash #F3F5EE. Hairline rules, no shadows, no boxed cards. Jost for labels/display (small caps tracking), Atkinson Hyperlegible for body, Red Hat Mono only for call numbers and data. Workflow states are catalogue stamps, not pills. Square corners. Grid pitch from the logo's pixel squares (12px module).

STORY: Visitor sees a lab catalogue, searches it, reads records with explicit fields (AUTEURS · ANNÉE · RANG · DOI), trusts the ranks. Members see the same record language in their workspace.

FIRST VIEWPORT: Lowercase black wordmark with 3×3 green pixel mark, institution line beside it; nav as green guide tabs on a 3px green drawer rule; home main: left column "Fonds du laboratoire" counts with mono codes, right a full-width catalogue query bar (green label cell, black 2px frame) with operator hint, then latest publications as ruled records with call number margin and rank square (Q1 inverted black/green).

FORM: Catalogue de bibliothèque, position 1 (assigned by the roll). Raises: no boxed cards (cracktro); workflow state as stamp (cutting-bench); visible modular grid from logo pixels (bauhaus). seed:2328218a781f1501. Code-led. Signature move: guide tabs + call numbers on every record.

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
