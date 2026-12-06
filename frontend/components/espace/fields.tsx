"use client";
import { useState } from "react";
import { buttonVariants } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import type { FieldErrors } from "@/lib/api/send";
import { cn } from "@/lib/utils";
import { t } from "@/messages/fr";

/** Label + control + help + server error, wired for screen readers (aria-describedby). */
export function FormField({
  name,
  label,
  help,
  errors,
  required,
  className,
  children,
}: {
  name: string;
  label: string;
  help?: string;
  errors?: FieldErrors;
  required?: boolean;
  className?: string;
  children: (props: { id: string; name: string; "aria-invalid"?: boolean; "aria-describedby"?: string; required?: boolean }) => React.ReactNode;
}) {
  const id = `f-${name}`;
  const error = errors?.[name];
  const describedBy = [help && `${id}-help`, error && `${id}-err`].filter(Boolean).join(" ") || undefined;
  return (
    <div className={cn("flex flex-col gap-1.5", className)}>
      <Label htmlFor={id}>
        {label}
        {required && <span aria-hidden className="text-destructive"> *</span>}
      </Label>
      {children({ id, name, "aria-invalid": error ? true : undefined, "aria-describedby": describedBy, required })}
      {help && <p id={`${id}-help`} className="text-xs text-muted-foreground">{help}</p>}
      {error && <p id={`${id}-err`} role="alert" className="text-xs text-destructive">{error}</p>}
    </div>
  );
}

type Common = { name: string; label: string; help?: string; errors?: FieldErrors; required?: boolean; className?: string };

export function TextField({ defaultValue, type = "text", ...p }: Common & { defaultValue?: string | number | null; type?: string; maxLength?: number; min?: number; max?: number; placeholder?: string; autoComplete?: string }) {
  const { name, label, help, errors, required, className, ...rest } = p;
  return (
    <FormField {...{ name, label, help, errors, required, className }}>
      {(f) => <Input {...f} {...rest} type={type} defaultValue={defaultValue ?? ""} className="h-9" />}
    </FormField>
  );
}

/** File picker in the app's language (the native one follows the browser), with the current image. */
export function FileField({ accept, preview, ...p }: Common & { accept?: string; preview?: string | null }) {
  const [chosen, setChosen] = useState("");
  const f = t.espace.file;
  return (
    <FormField {...p}>
      {(props) => (
        <div className="flex items-center gap-3">
          {preview && (
            // eslint-disable-next-line @next/next/no-img-element -- media served by Caddy
            <img src={preview} alt={f.current} className="size-12 shrink-0 border border-rule object-cover" />
          )}
          <input {...props} type="file" accept={accept} className="peer sr-only" onChange={(e) => setChosen(e.target.files?.[0]?.name ?? "")} />
          <label
            htmlFor={props.id}
            className={buttonVariants({ variant: "outline", size: "sm", className: "cursor-pointer peer-focus-visible:outline-2 peer-focus-visible:outline-offset-2 peer-focus-visible:outline-ring" })}
          >
            {f.choose}
          </label>
          <span className="min-w-0 truncate text-sm text-muted-foreground">{chosen || f.none}</span>
        </div>
      )}
    </FormField>
  );
}

export function TextAreaField({ defaultValue, rows = 4, maxLength, ...p }: Common & { defaultValue?: string | null; rows?: number; maxLength?: number }) {
  return (
    <FormField {...p}>
      {(f) => <Textarea {...f} rows={rows} maxLength={maxLength} defaultValue={defaultValue ?? ""} />}
    </FormField>
  );
}

export const selectClass =
  "h-9 w-full rounded-lg border border-input bg-background px-2.5 text-sm outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50 aria-invalid:border-destructive disabled:cursor-not-allowed disabled:bg-input/50 disabled:opacity-50";

export function SelectField({ options, defaultValue, emptyLabel, onChange, ...p }: Common & { options: readonly (readonly [string | number, string])[]; defaultValue?: string | number | null; emptyLabel?: string; onChange?: (v: string) => void }) {
  return (
    <FormField {...p}>
      {(f) => (
        <select {...f} defaultValue={defaultValue ?? ""} className={selectClass} onChange={(e) => onChange?.(e.target.value)}>
          {emptyLabel !== undefined && <option value="">{emptyLabel}</option>}
          {options.map(([v, l]) => (
            <option key={v} value={v}>{l}</option>
          ))}
        </select>
      )}
    </FormField>
  );
}

export function CheckboxField({ name, label, defaultChecked, help }: { name: string; label: string; defaultChecked?: boolean; help?: string }) {
  return (
    <div className="flex items-start gap-2">
      <Checkbox id={`f-${name}`} name={name} defaultChecked={defaultChecked} value="true" />
      <div>
        <Label htmlFor={`f-${name}`}>{label}</Label>
        {help && <p className="text-xs text-muted-foreground">{help}</p>}
      </div>
    </div>
  );
}

/** Multi-choice as a scrollable checkbox list (accessible, no extra dependency). */
export function CheckboxList({ name, label, options, defaultValue = [], errors }: { name: string; label: string; options: readonly (readonly [number, string])[]; defaultValue?: number[]; errors?: FieldErrors }) {
  return (
    <fieldset className="flex flex-col gap-1.5">
      <legend className="mb-1.5 text-sm font-medium">{label}</legend>
      <div className="max-h-48 overflow-y-auto rounded-lg border p-2">
        {options.map(([v, l]) => (
          <label key={v} className="flex items-center gap-2 px-1 py-1 text-sm hover:bg-wash">
            <input type="checkbox" name={name} value={v} defaultChecked={defaultValue.includes(v)} className="size-4 accent-primary" />
            {l}
          </label>
        ))}
      </div>
      {errors?.[name] && <p role="alert" className="text-xs text-destructive">{errors[name]}</p>}
    </fieldset>
  );
}

/** Read typed values back from a FormData (empty string → null, checkboxes, multi-values). */
export function formValues(form: FormData, spec: { ints?: string[]; bools?: string[]; lists?: string[]; nullable?: string[] }) {
  const out: Record<string, unknown> = {};
  for (const [k, v] of form.entries()) {
    if (v instanceof File || spec.lists?.includes(k)) continue;
    out[k] = v;
  }
  for (const k of spec.ints ?? []) out[k] = out[k] === "" || out[k] === undefined ? null : Number(out[k]);
  for (const k of spec.bools ?? []) out[k] = form.get(k) === "true" || form.get(k) === "on";
  for (const k of spec.lists ?? []) out[k] = form.getAll(k).map(Number);
  for (const k of spec.nullable ?? []) if (out[k] === "") out[k] = null;
  return out;
}
