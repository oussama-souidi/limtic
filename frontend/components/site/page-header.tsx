/** Section heading of the catalogue: title on a black rule, actions to the right. */
export function PageHeader({
  title,
  description,
  children,
}: {
  title: string;
  description?: React.ReactNode;
  children?: React.ReactNode;
}) {
  return (
    <div className="flex flex-col gap-4 border-b border-foreground pb-5 md:flex-row md:items-end md:justify-between">
      <div>
        <h1 className="font-display text-3xl leading-tight font-medium md:text-4xl">{title}</h1>
        {description && <p className="mt-2 max-w-measure text-muted-foreground">{description}</p>}
      </div>
      {children}
    </div>
  );
}
