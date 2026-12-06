"use client";
import { useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import type { z } from "zod";
import { send, type FieldErrors } from "@/lib/api/send";
import { check } from "@/lib/validate";
import { t } from "@/messages/fr";

/** Side panel holding a create/edit form. The parent controls `open` and handles submit. */
export function FormSheet({
  open,
  onOpenChange,
  title,
  description,
  onSubmit,
  pending,
  errors,
  footer,
  children,
}: {
  open: boolean;
  onOpenChange: (o: boolean) => void;
  title: string;
  description?: string;
  onSubmit: (fd: FormData) => void;
  pending?: boolean;
  errors?: FieldErrors;
  footer?: React.ReactNode;
  children: React.ReactNode;
}) {
  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent side="right" className="w-full overflow-y-auto sm:max-w-lg">
        <SheetHeader>
          <SheetTitle>{title}</SheetTitle>
          {description && <SheetDescription>{description}</SheetDescription>}
        </SheetHeader>
        <form
          className="flex flex-col gap-4 px-4 pb-6"
          noValidate
          onSubmit={(e) => {
            e.preventDefault();
            onSubmit(new FormData(e.currentTarget));
          }}
        >
          {errors?.detail && <p role="alert" className="text-sm text-destructive">{errors.detail}</p>}
          {children}
          <div className="flex justify-between gap-2 pt-2">
            <div>{footer}</div>
            <Button type="submit" disabled={pending}>{pending ? t.espace.actions.saving : t.espace.actions.save}</Button>
          </div>
        </form>
      </SheetContent>
    </Sheet>
  );
}

/** Shared state for list pages that edit rows in a FormSheet. */
export function useCrud<T extends { id: number }>(base: string, reload: () => void) {
  const [editing, setEditing] = useState<T | "new" | null>(null);
  const [errors, setErrors] = useState<FieldErrors>({});
  const [pending, setPending] = useState(false);
  const open = (row: T | "new") => { setErrors({}); setEditing(row); };
  async function save(values: Record<string, unknown>, schema?: z.ZodType) {
    const invalid = schema && check(schema, values);
    if (invalid) { setErrors(invalid); return null; }
    setPending(true);
    const isNew = editing === "new";
    const r = await send<T>(isNew ? base : `${base}${(editing as T).id}/`, isNew ? "POST" : "PATCH", values);
    setPending(false);
    if (!r.ok) { setErrors(r.errors); toast.error(r.errors.detail ?? t.espace.toast.error); return null; }
    toast.success(t.espace.toast.saved);
    setEditing(null);
    reload();
    return r.data;
  }
  async function remove(row: T) {
    const r = await send(`${base}${row.id}/`, "DELETE");
    if (r.ok) { toast.success(t.espace.toast.deleted); setEditing(null); reload(); }
    else toast.error(r.errors.detail ?? t.espace.toast.error);
  }
  return { editing, setEditing, open, errors, pending, save, remove };
}
