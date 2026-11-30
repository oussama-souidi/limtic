/** Display labels for enum values coming from the API (keep in sync with Django choices). */
export const categories = [
  ["ENSEIGNANT_CHERCHEUR", "Enseignants-chercheurs"],
  ["CADRE_ASSIMILE", "Cadres équivalents assistant"],
  ["DOCTORANT", "Doctorants"],
  ["MASTERIEN", "Mastériens"],
] as const;

export const categoryLabel: Record<string, string> = {
  ENSEIGNANT_CHERCHEUR: "Enseignant-chercheur",
  CADRE_ASSIMILE: "Cadre assimilé",
  DOCTORANT: "Doctorant",
  MASTERIEN: "Mastérien",
};

export const grades = [
  ["PES", "Professeur"],
  ["MC", "Maître de Conférences"],
  ["MT", "Maître Technologue"],
  ["MA", "Maître Assistant"],
  ["TECHNOLOGUE", "Technologue"],
  ["ASSISTANT_TECHNOLOGUE", "Assistant Technologue"],
  ["ASSISTANT", "Assistant"],
  ["AUTRE", "Autre"],
] as const;

export const memberStatuts = [
  ["ACTIF", "Actif"],
  ["RETRAITE", "Retraité"],
  ["PARTI", "Parti"],
] as const;

export const publicationTypes = [
  ["JOURNAL", "Article de journal"],
  ["CONF_INT", "Conférence internationale"],
  ["CONF_NAT", "Conférence nationale"],
  ["CHAPITRE", "Chapitre d'ouvrage"],
  ["OUVRAGE", "Ouvrage"],
  ["RAPPORT", "Rapport technique"],
] as const;

export const indexations = [
  ["WOS_JCR", "WOS / JCR"],
  ["SCOPUS", "Scopus"],
  ["AUTRE", "Autre"],
  ["AUCUNE", "Aucune"],
] as const;

export const roles = [
  ["MEMBRE", "Membre"],
  ["CHERCHEUR", "Chercheur"],
  ["ADMIN", "Administrateur"],
  ["SUPER_ADMIN", "Super-administrateur"],
] as const;

export const encadrementTypes = [
  ["THESE", "Thèse de doctorat"],
  ["MASTERE", "Mastère de recherche"],
] as const;

export const encadrementStatuts = [
  ["EN_COURS", "En cours"],
  ["SOUTENU", "Soutenu / diplômé"],
  ["ABANDON", "Abandon"],
] as const;
