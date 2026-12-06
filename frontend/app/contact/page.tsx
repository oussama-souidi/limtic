import type { Metadata } from "next";
import { Mail, MapPin, Phone, Share2 } from "lucide-react";
import { PageHeader } from "@/components/site/page-header";
import { ContactForm } from "@/components/events/contact-form";
import { t } from "@/messages/fr";

export const metadata: Metadata = { title: t.contact.title };

// Institut Supérieur d'Informatique, Ariana.
const LAT = 36.8665;
const LON = 10.1647;
const BBOX = [LON - 0.01, LAT - 0.006, LON + 0.01, LAT + 0.006].join(",");

export default function ContactPage() {
  const c = t.contact;
  return (
    <div className="flex flex-col gap-8">
      <PageHeader title={c.title} description={c.description} />
      <div className="grid gap-10 md:grid-cols-[1fr_1.2fr]">
        <div className="flex flex-col gap-6">
          <address className="flex flex-col gap-4 not-italic">
            <p className="flex gap-3">
              <MapPin className="mt-0.5 size-5 shrink-0 text-brand-ink" />
              <span>
                <span className="sr-only">{c.address} : </span>
                {c.addressLines.map((l) => (
                  <span key={l} className="block">
                    {l}
                  </span>
                ))}
              </span>
            </p>
            <p className="flex gap-3">
              <Phone className="size-5 shrink-0 text-brand-ink" />
              <span className="sr-only">{c.phone} : </span>
              <a href={`tel:${c.phoneNumber.replace(/\s/g, "")}`} className="hover:underline">
                {c.phoneNumber}
              </a>
            </p>
            <p className="flex gap-3">
              <Mail className="size-5 shrink-0 text-brand-ink" />
              <span className="sr-only">{c.email} : </span>
              <a href={`mailto:${c.emailAddress}`} className="hover:underline">
                {c.emailAddress}
              </a>
            </p>
            <p className="flex gap-3">
              <Share2 className="size-5 shrink-0 text-brand-ink" />
              <span className="sr-only">{c.social} : </span>
              {c.socialLinks.map(([name, href]) => (
                <a key={name} href={href} target="_blank" rel="noreferrer" className="text-brand-ink hover:underline">
                  {name}
                </a>
              ))}
            </p>
          </address>
          <section className="flex flex-col gap-2">
            <h2 className="text-lg font-semibold">{c.map}</h2>
            <iframe
              title={c.mapTitle}
              src={`https://www.openstreetmap.org/export/embed.html?bbox=${BBOX}&layer=mapnik&marker=${LAT},${LON}`}
              className="aspect-[4/3] w-full border border-foreground"
              loading="lazy"
            />
            <a
              href={`https://www.openstreetmap.org/?mlat=${LAT}&mlon=${LON}#map=17/${LAT}/${LON}`}
              target="_blank"
              rel="noreferrer"
              className="text-sm text-brand-ink hover:underline"
            >
              {c.openMap}
            </a>
          </section>
        </div>
        <section className="flex flex-col gap-4">
          <h2 className="text-lg font-semibold">{c.form.title}</h2>
          <ContactForm />
        </section>
      </div>
    </div>
  );
}
