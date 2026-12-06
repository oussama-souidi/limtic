"use client";
import { EditorContent, useEditor } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import { Bold, Heading2, Italic, List, ListOrdered, Quote } from "lucide-react";
import { t } from "@/messages/fr";

const e = t.events.admin.editor;

/** Tiptap editor. The HTML it produces is sanitized again by Django on save. */
export function RichTextEditor({ value, onChange, label }: { value: string; onChange: (html: string) => void; label: string }) {
  const editor = useEditor({
    extensions: [StarterKit],
    content: value,
    immediatelyRender: false,
    editorProps: {
      attributes: {
        "aria-label": label,
        class:
          "min-h-40 rounded-b-lg border border-t-0 border-input bg-background p-3 text-sm outline-none focus-visible:ring-3 focus-visible:ring-ring/50 [&_h2]:text-lg [&_h2]:font-semibold [&_ol]:list-decimal [&_ol]:pl-6 [&_ul]:list-disc [&_ul]:pl-6 [&_blockquote]:border-l-2 [&_blockquote]:pl-3",
      },
    },
    onUpdate: ({ editor }) => onChange(editor.getHTML()),
  });
  if (!editor) return null;
  const tools = [
    { label: e.bold, icon: Bold, run: () => editor.chain().focus().toggleBold().run(), active: editor.isActive("bold") },
    { label: e.italic, icon: Italic, run: () => editor.chain().focus().toggleItalic().run(), active: editor.isActive("italic") },
    { label: e.heading, icon: Heading2, run: () => editor.chain().focus().toggleHeading({ level: 2 }).run(), active: editor.isActive("heading") },
    { label: e.bulletList, icon: List, run: () => editor.chain().focus().toggleBulletList().run(), active: editor.isActive("bulletList") },
    { label: e.orderedList, icon: ListOrdered, run: () => editor.chain().focus().toggleOrderedList().run(), active: editor.isActive("orderedList") },
    { label: e.quote, icon: Quote, run: () => editor.chain().focus().toggleBlockquote().run(), active: editor.isActive("blockquote") },
  ];
  return (
    <div>
      <div role="toolbar" aria-label={label} className="flex gap-1 rounded-t-lg border border-input bg-muted p-1">
        {tools.map(({ label: l, icon: Icon, run, active }) => (
          <button
            key={l}
            type="button"
            onClick={run}
            aria-label={l}
            aria-pressed={active}
            className={`rounded p-1.5 hover:bg-background ${active ? "bg-background text-brand-ink" : "text-muted-foreground"}`}
          >
            <Icon className="size-4" />
          </button>
        ))}
      </div>
      <EditorContent editor={editor} />
    </div>
  );
}
