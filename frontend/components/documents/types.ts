import type { components } from "@/lib/api/schema";

type S = components["schemas"];
export type DocumentList = S["DocumentList"];
export type DocumentDetail = S["DocumentDetail"];
export type DocumentEdit = S["DocumentEdit"];
export type SearchResponse = S["SearchResponse"];
export type SearchHit = S["SearchHit"];
export type FacetValue = S["FacetValue"];
export type ThemesResponse = S["ThemesResponse"];
export type Evenement = S["EvenementList"];
export type EvenementDetail = S["EvenementDetail"];
export type EvenementWrite = S["EvenementWriteRequest"];
export type ContactMessage = S["ContactMessageAdmin"];
