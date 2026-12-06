"use client";
import { useEffect } from "react";
import { EspaceSidebar } from "@/components/espace/sidebar";
import { Skeleton } from "@/components/ui/skeleton";
import { hardNavigate, MeProvider, useFetchMe } from "@/lib/auth";

/**
 * Back-office shell. The real authorization is enforced by Django on every API call;
 * this guard only avoids showing an empty page to anonymous visitors.
 */
export default function EspaceLayout({ children }: LayoutProps<"/espace">) {
  const me = useFetchMe();
  useEffect(() => {
    if (me === null) hardNavigate(`/connexion?next=${encodeURIComponent(window.location.pathname)}`);
  }, [me]);
  if (!me) return <Skeleton className="h-64 w-full" />;
  return (
    <MeProvider value={me}>
      <div className="grid gap-8 md:grid-cols-[14rem_1fr]">
        <aside className="min-w-0">
          <EspaceSidebar />
        </aside>
        <div className="min-w-0">{children}</div>
      </div>
    </MeProvider>
  );
}
