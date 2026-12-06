"use client";
/** Native select for GET filter forms: applies on change, and still works without JS (Filtrer). */
export function FilterSelect({
  name,
  label,
  value,
  options,
  allLabel,
}: {
  name: string;
  label: string;
  value?: string;
  options: readonly (readonly [string, string])[];
  allLabel: string;
}) {
  return (
    <label className="flex w-full max-w-full flex-col gap-1 text-sm sm:w-auto">
      <span className="sr-only">{label}</span>
      <select
        name={name}
        defaultValue={value ?? ""}
        onChange={(e) => e.currentTarget.form?.requestSubmit()}
        className="h-9 w-full max-w-full truncate border sm:w-auto sm:max-w-64 border-input bg-background px-2.5 text-sm outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50"
      >
        <option value="">{allLabel}</option>
        {options.map(([v, l]) => (
          <option key={v} value={v}>
            {l}
          </option>
        ))}
      </select>
    </label>
  );
}
