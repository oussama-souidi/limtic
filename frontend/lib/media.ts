/** Django returns absolute media URLs built from the internal host; keep only the path. */
export function mediaUrl(url?: string | null) {
  if (!url) return undefined;
  try {
    return new URL(url).pathname;
  } catch {
    return url;
  }
}

export function initials(prenom: string, nom: string) {
  return `${prenom[0] ?? ""}${nom[0] ?? ""}`.toUpperCase();
}
