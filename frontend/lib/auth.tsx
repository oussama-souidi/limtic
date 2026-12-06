"use client";
import { createContext, useContext, useEffect, useState } from "react";
import { browserApi } from "@/lib/api/browser";
import type { Me } from "@/lib/api/types";

/** Current user from the Django session (null = anonymous, undefined = loading). */
export function useFetchMe() {
  const [me, setMe] = useState<Me | null | undefined>(undefined);
  useEffect(() => {
    browserApi.GET("/api/auth/me/").then(({ data }) => setMe(data ?? null));
  }, []);
  return me;
}

const MeContext = createContext<Me | null>(null);
export const MeProvider = MeContext.Provider;

/** Logged-in user inside the /espace back-office (guaranteed by app/espace/layout.tsx). */
export function useMe(): Me {
  const me = useContext(MeContext);
  if (!me) throw new Error("useMe() must be used inside app/espace");
  return me;
}

/** Full page loads on purpose: they drop all client state and the router's prefetch cache. */
export function hardNavigate(path: string) {
  window.location.assign(path);
}

export async function logout() {
  await browserApi.POST("/api/auth/logout/");
  try {
    // The assistant's conversation belongs to the session that is ending.
    sessionStorage.removeItem("limtic-qa-conversation-v1");
    sessionStorage.removeItem("limtic-qa-open");
  } catch {
    // storage blocked: nothing was kept
  }
  hardNavigate("/");
}
