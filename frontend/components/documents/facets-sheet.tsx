"use client";
import { SlidersHorizontal } from "lucide-react";
import { buttonVariants } from "@/components/ui/button";
import { Sheet, SheetContent, SheetTitle, SheetTrigger } from "@/components/ui/sheet";
import { t } from "@/messages/fr";

/** On small screens the facets open in a side panel. */
export function FacetsSheet({ children }: { children: React.ReactNode }) {
  return (
    <Sheet>
      <SheetTrigger render={<button className={buttonVariants({ variant: "outline", className: "md:hidden" })} />}>
        <SlidersHorizontal /> {t.documents.search.filters}
      </SheetTrigger>
      <SheetContent side="left" className="overflow-y-auto p-6">
        <SheetTitle>{t.documents.search.filters}</SheetTitle>
        {children}
      </SheetContent>
    </Sheet>
  );
}
