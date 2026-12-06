import type { FieldSpec } from "@/components/espace/rapport/fiche-tab";
import { t } from "@/messages/fr";

/** Report record types (F10–F12, F16, F17): list columns and form fields. */
const f = t.reports.fields;

export const KINDS: { key: string; adminOnly?: boolean; endpoint: string; columns: [string, string][]; fields: FieldSpec[] }[] = [
  { key: "brevets", endpoint: "/api/report/fiches/brevets/", columns: [["reference", f.reference], ["intitule", f.intitule], ["annee", f.annee]], fields: [
    { name: "type", label: f.type, kind: "select", required: true, options: [["INNORPI", "INNORPI"], ["PCT", "PCT"], ["AUTRE", "Autre"]] },
    { name: "reference", label: f.reference, kind: "text", required: true },
    { name: "intitule", label: f.intitule, kind: "text", required: true },
    { name: "inventeurs", label: f.inventeurs, kind: "members" },
    { name: "inventeurs_externes", label: f.inventeursExternes, kind: "text" },
    { name: "etat", label: f.etat, kind: "select", options: [["DEPOSE", "Déposé"], ["DELIVRE", "Délivré"]] },
  ] },
  { key: "obtentions", endpoint: "/api/report/fiches/obtentions/", columns: [["titre", f.titre], ["reference", f.reference], ["annee", f.annee]], fields: [
    { name: "titre", label: f.titre, kind: "text", required: true },
    { name: "reference", label: f.reference, kind: "text", required: true },
    { name: "obtenteurs", label: f.obtenteurs, kind: "text" },
  ] },
  { key: "habilitations", endpoint: "/api/report/fiches/habilitations/", columns: [["titre", f.titre], ["annee", f.annee]], fields: [
    { name: "titre", label: f.titre, kind: "text", required: true },
    { name: "titulaire", label: f.titulaire, kind: "member", required: true },
    { name: "encadreur", label: f.encadreur, kind: "member", required: true },
    { name: "nature", label: f.nature, kind: "select", required: true, options: [["HABILITATION", "Habilitation universitaire"], ["AGREGATION_HU", "Agrégation HU"]] },
  ] },
  { key: "conventions", adminOnly: true, endpoint: "/api/report/fiches/conventions/", columns: [["reference", f.reference], ["partenaire", f.partenaire], ["annee", f.annee]], fields: [
    { name: "reference", label: f.reference, kind: "text", required: true },
    { name: "type", label: f.type, kind: "select", required: true, options: [["SOCIO_ECONOMIQUE", "Milieu socio-économique"], ["COOP_INTERNATIONALE", "Coopération internationale"], ["AUTRE", "Autre"]] },
    { name: "partenaire", label: f.partenaire, kind: "text" },
    { name: "pays", label: f.pays, kind: "text" },
    { name: "secteur", label: f.secteur, kind: "text" },
    { name: "objet", label: f.objet, kind: "textarea" },
    { name: "date_debut", label: f.dateDebut, kind: "date" },
    { name: "date_fin", label: f.dateFin, kind: "date" },
    { name: "responsable", label: f.responsable, kind: "member" },
  ] },
  { key: "projets", endpoint: "/api/report/fiches/projets/", columns: [["intitule", f.intitule], ["type", f.type], ["annee", f.annee]], fields: [
    { name: "intitule", label: f.intitule, kind: "text", required: true },
    { name: "type", label: f.type, kind: "select", required: true, options: [["NATIONAL", "National"], ["INTERNATIONAL", "International"], ["CONTRAT", "Contrat"]] },
    { name: "coordinateur", label: f.coordinateur, kind: "member" },
    { name: "coordinateur_externe", label: f.coordinateurExterne, kind: "text" },
    { name: "financeur", label: f.financeur, kind: "text" },
    { name: "date_debut", label: f.dateDebut, kind: "date" },
    { name: "date_fin", label: f.dateFin, kind: "date" },
    { name: "membres", label: f.membres, kind: "members" },
  ] },
];
