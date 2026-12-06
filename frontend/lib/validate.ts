import { z } from "zod";
import type { FieldErrors } from "@/lib/api/send";
import { t } from "@/messages/fr";

/** Run a zod schema in the browser; errors come back in the same shape as DRF's, keyed by field. */
export function check(schema: z.ZodType, values: unknown): FieldErrors | null {
  const r = schema.safeParse(values);
  if (r.success) return null;
  const out: FieldErrors = {};
  for (const issue of r.error.issues) out[issue.path.join(".") || "detail"] ??= issue.message;
  return out;
}

// Client mirrors of the server rules (the server still validates everything).
const v = t.espace.validation;
const text = (max: number, required = false) => {
  const s = z.string().trim().max(max, v.tooLong(max));
  return required ? s.min(1, v.required) : s;
};
const year = z.number({ error: v.year }).int(v.year).min(1990, v.year).max(2100, v.year);

export const axeSchema = z.object({ intitule: text(255, true) });

export const compteSchema = z.object({ email: z.email(v.email) });

export const encadrementSchema = z
  .object({
    sujet: text(500, true),
    annee_premiere_inscription: year,
    promotion: text(20).optional(),
    mention: text(60).optional(),
    statut: z.string(),
    date_soutenance: z.string().nullable(),
  })
  .refine((e) => e.statut !== "SOUTENU" || !!e.date_soutenance, {
    path: ["date_soutenance"], message: v.defenceDate,
  });

export const membreDatesSchema = z
  .object({ date_entree: z.string().nullable(), date_sortie: z.string().nullable() })
  .refine((m) => !m.date_entree || !m.date_sortie || m.date_sortie >= m.date_entree, {
    path: ["date_sortie"], message: v.exitBeforeEntry,
  });

export const passwordSchema = z
  .object({
    password: z.string().min(8, v.passwordShort).refine((p) => !/^\d+$/.test(p), v.passwordNumeric),
    password2: z.string(),
  })
  .refine((p) => p.password === p.password2, {
    path: ["password2"], message: t.public.password.mismatch,
  });
