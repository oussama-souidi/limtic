"use client";
import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { ArrowDown, ArrowLeft, ArrowUp, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { PageHeader } from "@/components/site/page-header";
import type { EvenementDetail } from "@/components/documents/types";
import { postForm } from "@/components/events/post-form";
import { RichTextEditor } from "@/components/events/rich-text-editor";
import { browserApi } from "@/lib/api/browser";
import { mediaUrl } from "@/lib/media";
import { t } from "@/messages/fr";

const a = t.events.admin;
type Speaker = { nom: string; affiliation: string; titre_intervention: string };
type Form = {
  titre: string;
  type: string;
  date_debut: string;
  date_fin: string;
  lieu: string;
  description: string;
  programme: string;
  organise_par_labo: boolean;
  organisateurs: string;
  intervenants: Speaker[];
};
const EMPTY: Form = {
  titre: "",
  type: "SEMINAIRE",
  date_debut: "",
  date_fin: "",
  lieu: "",
  description: "",
  programme: "",
  organise_par_labo: true,
  organisateurs: "LIMTIC",
  intervenants: [],
};

/** ISO <-> value of <input type="datetime-local"> (browser local time). */
function toLocal(iso?: string | null) {
  if (!iso) return "";
  const d = new Date(iso);
  return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
}
const toIso = (local: string) => (local ? new Date(local).toISOString() : null);

const selectClass = "h-9 rounded-lg border border-input bg-background px-2.5 text-sm";

export default function EventEditPage() {
  const slug = useParams<{ slug: string }>().slug;
  const isNew = slug === "nouveau";
  const router = useRouter();
  const [form, setForm] = useState<Form | null>(isNew ? EMPTY : null);
  const [ev, setEv] = useState<EvenementDetail | null>(null);
  const [dragged, setDragged] = useState<number | null>(null);

  const load = useCallback(async () => {
    if (isNew) return;
    const { data } = await browserApi.GET("/api/evenements/{slug}/", { params: { path: { slug } } });
    if (!data) return;
    setEv(data);
    setForm({
      titre: data.titre,
      type: data.type,
      date_debut: toLocal(data.date_debut),
      date_fin: toLocal(data.date_fin),
      lieu: data.lieu ?? "",
      description: data.description ?? "",
      programme: data.programme ?? "",
      organise_par_labo: data.organise_par_labo ?? true,
      organisateurs: data.organisateurs ?? "",
      intervenants: data.intervenants.map((i) => ({ nom: i.nom, affiliation: i.affiliation ?? "", titre_intervention: i.titre_intervention ?? "" })),
    });
  }, [isNew, slug]);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- fetch on mount
    load();
  }, [load]);

  if (!form) return <p className="text-muted-foreground">{t.common.states.loading}</p>;
  const set = <K extends keyof Form>(key: K, value: Form[K]) => setForm({ ...form, [key]: value });
  const setSpeaker = (i: number, patch: Partial<Speaker>) =>
    set("intervenants", form.intervenants.map((s, j) => (j === i ? { ...s, ...patch } : s)));

  async function save(e: React.FormEvent) {
    e.preventDefault();
    if (!form) return;
    const body = {
      ...form,
      type: form.type as never,
      date_debut: toIso(form.date_debut) ?? "",
      date_fin: toIso(form.date_fin),
      intervenants: form.intervenants.filter((s) => s.nom.trim()),
    };
    const res = isNew
      ? await browserApi.POST("/api/evenements/", { body })
      : await browserApi.PATCH("/api/evenements/{slug}/", { params: { path: { slug } }, body });
    const err = res.error as Record<string, unknown> | undefined;
    if (err || !res.data) return toast.error(Object.values(err ?? {}).flat().join(" ") || a.error);
    toast.success(a.saved);
    if (isNew) router.replace(`/espace/evenements/${res.data.slug}`);
    else load();
  }

  async function uploadFile(field: "image" | "programme_pdf", file?: File) {
    if (!file) return;
    const fd = new FormData();
    fd.append(field, file);
    const res = await postForm(`/api/evenements/${slug}/fichiers/`, fd);
    if (!res.ok) return toast.error(a.error);
    toast.success(a.saved);
    load();
  }

  async function addPhotos(files: FileList | null) {
    for (const file of Array.from(files ?? [])) {
      const fd = new FormData();
      fd.append("image", file);
      const res = await postForm(`/api/evenements/${slug}/photos/`, fd);
      if (!res.ok) toast.error(`${file.name} : ${a.error}`);
    }
    load();
  }

  async function caption(id: number, legende: string) {
    await browserApi.PATCH("/api/evenements/{slug}/photos/{photo_id}/", {
      params: { path: { slug, photo_id: String(id) } },
      body: { legende } as never,
    });
  }

  async function deletePhoto(id: number) {
    await browserApi.DELETE("/api/evenements/{slug}/photos/{photo_id}/", { params: { path: { slug, photo_id: String(id) } } });
    load();
  }

  async function reorder(ids: number[]) {
    const { data } = await browserApi.POST("/api/evenements/{slug}/photos/ordre/", { params: { path: { slug } }, body: { ids } });
    if (data && ev) setEv({ ...ev, photos: data });
  }

  function move(from: number, to: number) {
    if (!ev || to < 0 || to >= ev.photos.length) return;
    const ids = ev.photos.map((p) => p.id);
    const [id] = ids.splice(from, 1);
    ids.splice(to, 0, id);
    reorder(ids);
  }

  return (
    <div className="flex flex-col gap-6">
      <PageHeader title={isNew ? a.create : form.titre}>
        <Link href="/espace/evenements" className="inline-flex items-center gap-1 text-sm text-brand-ink hover:underline">
          <ArrowLeft className="size-4" /> {a.back}
        </Link>
      </PageHeader>
      <form onSubmit={save} className="flex flex-col gap-4">
        <label className="flex flex-col gap-1 text-sm font-medium">
          {a.fields.titre}
          <Input required value={form.titre} onChange={(e) => set("titre", e.target.value)} />
        </label>
        <div className="grid gap-4 sm:grid-cols-3">
          <label className="flex flex-col gap-1 text-sm font-medium">
            {a.fields.type}
            <select value={form.type} onChange={(e) => set("type", e.target.value)} className={selectClass}>
              {t.events.types.map(([v, l]) => (
                <option key={v} value={v}>
                  {l}
                </option>
              ))}
            </select>
          </label>
          <label className="flex flex-col gap-1 text-sm font-medium">
            {a.fields.debut}
            <Input type="datetime-local" required value={form.date_debut} onChange={(e) => set("date_debut", e.target.value)} />
          </label>
          <label className="flex flex-col gap-1 text-sm font-medium">
            {a.fields.fin}
            <Input type="datetime-local" value={form.date_fin} onChange={(e) => set("date_fin", e.target.value)} />
          </label>
        </div>
        <label className="flex flex-col gap-1 text-sm font-medium">
          {a.fields.lieu}
          <Input value={form.lieu} onChange={(e) => set("lieu", e.target.value)} />
        </label>
        <div className="flex flex-col gap-1 text-sm font-medium">
          {a.fields.description}
          <RichTextEditor label={a.fields.description} value={form.description} onChange={(html) => set("description", html)} />
        </div>
        <div className="flex flex-col gap-1 text-sm font-medium">
          {a.fields.programme}
          <RichTextEditor label={a.fields.programme} value={form.programme} onChange={(html) => set("programme", html)} />
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={form.organise_par_labo} onChange={(e) => set("organise_par_labo", e.target.checked)} />
            {a.fields.organiseParLabo}
          </label>
          <label className="flex flex-col gap-1 text-sm font-medium">
            {a.fields.organisateurs}
            <Input value={form.organisateurs} onChange={(e) => set("organisateurs", e.target.value)} />
          </label>
        </div>

        <fieldset className="flex flex-col gap-2">
          <legend className="text-sm font-medium">{a.speakers}</legend>
          {form.intervenants.map((s, i) => (
            <div key={i} className="grid gap-2 sm:grid-cols-[1fr_1fr_1.5fr_auto]">
              <Input aria-label={a.speaker.nom} placeholder={a.speaker.nom} value={s.nom} onChange={(e) => setSpeaker(i, { nom: e.target.value })} />
              <Input aria-label={a.speaker.affiliation} placeholder={a.speaker.affiliation} value={s.affiliation} onChange={(e) => setSpeaker(i, { affiliation: e.target.value })} />
              <Input aria-label={a.speaker.titre} placeholder={a.speaker.titre} value={s.titre_intervention} onChange={(e) => setSpeaker(i, { titre_intervention: e.target.value })} />
              <Button type="button" variant="ghost" aria-label={a.remove} onClick={() => set("intervenants", form.intervenants.filter((_, j) => j !== i))}>
                <Trash2 />
              </Button>
            </div>
          ))}
          <Button
            type="button"
            variant="outline"
            className="self-start"
            onClick={() => set("intervenants", [...form.intervenants, { nom: "", affiliation: "", titre_intervention: "" }])}
          >
            {a.addSpeaker}
          </Button>
        </fieldset>
        <Button type="submit" className="self-start">
          {a.save}
        </Button>
      </form>

      {isNew || !ev ? (
        <p className="text-sm text-muted-foreground">{a.saveFirst}</p>
      ) : (
        <>
          <section className="grid gap-4 border-t pt-6 sm:grid-cols-2">
            <label className="flex flex-col gap-1 text-sm font-medium">
              {a.fields.image}
              <input type="file" accept="image/*" onChange={(e) => uploadFile("image", e.target.files?.[0])} />
              {ev.image && (
                // eslint-disable-next-line @next/next/no-img-element -- media served by Caddy
                <img src={mediaUrl(ev.image)} alt="" className="mt-2 h-24 w-36 rounded object-cover" />
              )}
            </label>
            <label className="flex flex-col gap-1 text-sm font-medium">
              {a.fields.programmePdf}
              <input type="file" accept="application/pdf" onChange={(e) => uploadFile("programme_pdf", e.target.files?.[0])} />
              {ev.programme_pdf && (
                <a href={mediaUrl(ev.programme_pdf)} className="text-brand-ink hover:underline">
                  {t.events.programmePdf}
                </a>
              )}
            </label>
          </section>
          <section className="flex flex-col gap-3 border-t pt-6">
            <h2 className="text-lg font-semibold">{a.photos}</h2>
            <label className="flex flex-col gap-1 text-sm">
              {a.addPhotos}
              <input type="file" accept="image/*" multiple onChange={(e) => addPhotos(e.target.files)} />
            </label>
            <p className="text-xs text-muted-foreground">{a.dragHint}</p>
            <ul className="grid grid-cols-2 gap-3 md:grid-cols-4">
              {ev.photos.map((p, i) => (
                <li
                  key={p.id}
                  draggable
                  onDragStart={() => setDragged(i)}
                  onDragOver={(e) => e.preventDefault()}
                  onDrop={() => {
                    if (dragged !== null) move(dragged, i);
                    setDragged(null);
                  }}
                  className="flex cursor-move flex-col gap-1 rounded-lg border p-2"
                >
                  {/* eslint-disable-next-line @next/next/no-img-element -- media served by Caddy */}
                  <img src={mediaUrl(p.image)} alt={p.legende || ""} className="aspect-[4/3] w-full rounded object-cover" />
                  <Input aria-label={a.caption} placeholder={a.caption} defaultValue={p.legende ?? ""} onBlur={(e) => caption(p.id, e.target.value)} />
                  <div className="flex justify-between">
                    <Button type="button" variant="ghost" size="icon-sm" aria-label={a.moveUp} onClick={() => move(i, i - 1)}>
                      <ArrowUp />
                    </Button>
                    <Button type="button" variant="ghost" size="icon-sm" aria-label={a.moveDown} onClick={() => move(i, i + 1)}>
                      <ArrowDown />
                    </Button>
                    <Button type="button" variant="ghost" size="icon-sm" aria-label={a.remove} onClick={() => deletePhoto(p.id)}>
                      <Trash2 />
                    </Button>
                  </div>
                </li>
              ))}
            </ul>
          </section>
        </>
      )}
    </div>
  );
}
