/** Ruled section head of the catalogue: small-caps title on a black rule, optional link right. */
export function SectionHead({ id, title, aside }: { id?: string; title: string; aside?: React.ReactNode }) {
  return (
    <div className="flex items-baseline justify-between gap-4 border-b border-foreground pb-2">
      <h2 id={id} className="field-label text-[0.8125rem]">
        {title}
      </h2>
      {aside}
    </div>
  );
}
