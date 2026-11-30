/** Display labels for enum values coming from the API (keep in sync with Django choices). */
export const categories = [
  ["ENSEIGNANT_CHERCHEUR", "Enseignants-chercheurs"],
  ["CADRE_ASSIMILE", "Cadres équivalents assistant"],
  ["DOCTORANT", "Doctorants"],
  ["MASTERIEN", "Mastériens"],
] as const;

export const grades = [
  ["PES", "Professeur"],
  ["MC", "Maître de Conférences"],
  ["MT", "Maître Technologue"],
  ["MA", "Maître Assistant"],
  ["TECHNOLOGUE", "Technologue"],
  ["ASSISTANT", "Assistant"],
] as const;

export const publicationTypes = [
  ["JOURNAL", "Article de journal"],
  ["CONF_INT", "Conférence internationale"],
  ["CONF_NAT", "Conférence nationale"],
  ["CHAPITRE", "Chapitre d'ouvrage"],
  ["OUVRAGE", "Ouvrage"],
  ["RAPPORT", "Rapport technique"],
] as const;
