import Image from "next/image";
import { cn } from "@/lib/utils";
import { t } from "@/messages/fr";

// Official logos (public/brand), made transparent, with a dark-mode variant whose ink is light.
// Light and dark images are both in the page; the `dark` class shows the right one.

/** LIMTIC mark + wordmark. Height from the className (default 40px). */
export function LimticLogo({ className }: { className?: string }) {
  return (
    <span className={cn("relative block h-10 w-auto", className)}>
      <Image src="/brand/limtic-logo.png" alt={t.common.labName} width={861} height={120} priority
        className="h-full w-auto dark:hidden" />
      <Image src="/brand/limtic-logo-dark.png" alt={t.common.labName} width={861} height={120} priority
        className="hidden h-full w-auto dark:block" />
    </span>
  );
}

/** Institut Supérieur d'Informatique, the lab's host institution. */
export function IsiLogo({ className }: { className?: string }) {
  return (
    <span className={cn("relative block h-10 w-auto", className)}>
      <Image src="/brand/isi-logo.png" alt={t.common.isiName} width={261} height={80}
        className="h-full w-auto dark:hidden" />
      <Image src="/brand/isi-logo-dark.png" alt={t.common.isiName} width={261} height={80}
        className="hidden h-full w-auto dark:block" />
    </span>
  );
}

/** The LIMTIC mark alone (green pixels and door), the same in both modes. */
export function LogoMark({ className }: { className?: string }) {
  return (
    <Image src="/brand/limtic-mark.png" alt="" aria-hidden width={197} height={128}
      className={cn("h-8 w-auto shrink-0", className)} />
  );
}
