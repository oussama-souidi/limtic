export const espace = {
  title: "Mon espace",
  welcome: (name: string) => `Bonjour ${name}`,
  role: {
    SUPER_ADMIN: "Super-administrateur",
    ADMIN: "Administrateur",
    CHERCHEUR: "Chercheur",
    MEMBRE: "Membre",
  },
  myProfile: "Voir ma page publique",
  comingSoon: "Module en cours de développement.",
} as const;
