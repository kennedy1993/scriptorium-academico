import Highlight from "@tiptap/extension-highlight";
import Placeholder from "@tiptap/extension-placeholder";
import { Table } from "@tiptap/extension-table";
import TableCell from "@tiptap/extension-table-cell";
import TableHeader from "@tiptap/extension-table-header";
import TableRow from "@tiptap/extension-table-row";
import Underline from "@tiptap/extension-underline";
import { EditorContent, useEditor } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import {
  Bold,
  Heading1,
  Heading2,
  Heading3,
  Highlighter,
  Italic,
  List,
  ListOrdered,
  Quote,
  Redo2,
  Table as TableIcon,
  Underline as UnderlineIcon,
  Undo2,
} from "lucide-react";
import { useEffect, useRef } from "react";

import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

interface AcademicEditorProps {
  sectionId: string;
  content: Record<string, unknown>;
  onChange: (json: Record<string, unknown>) => void;
}

export function AcademicEditor({
  sectionId,
  content,
  onChange,
}: AcademicEditorProps) {
  const suppressChangeRef = useRef(false);
  const lastSectionIdRef = useRef(sectionId);

  const editor = useEditor({
    extensions: [
      StarterKit.configure({
        heading: { levels: [1, 2, 3] },
      }),
      Underline,
      Highlight,
      Placeholder.configure({
        placeholder:
          "Redija esta seção aqui. Utilize os cabeçalhos para estruturar subtópicos e apoie-se nas orientações e notas ao lado...",
      }),
      Table.configure({ resizable: true }),
      TableRow,
      TableHeader,
      TableCell,
    ],
    content: content as Parameters<typeof useEditor>[0]["content"],
    onUpdate: ({ editor: instance }) => {
      if (suppressChangeRef.current) return;
      onChange(instance.getJSON() as Record<string, unknown>);
    },
  });

  useEffect(() => {
    if (!editor) return;
    const switchedSection = lastSectionIdRef.current !== sectionId;
    const currentStr = JSON.stringify(editor.getJSON());
    const incomingStr = JSON.stringify(content);

    if (switchedSection || currentStr !== incomingStr) {
      suppressChangeRef.current = true;
      editor.commands.setContent(
        content as Parameters<typeof editor.commands.setContent>[0],
        { emitUpdate: false }
      );
      lastSectionIdRef.current = sectionId;
      suppressChangeRef.current = false;
    }
  }, [editor, sectionId, content]);

  if (!editor) return null;

  const toolbarButtons = [
    {
      label: "Título 1",
      icon: Heading1,
      active: editor.isActive("heading", { level: 1 }),
      onClick: () => editor.chain().focus().toggleHeading({ level: 1 }).run(),
    },
    {
      label: "Título 2",
      icon: Heading2,
      active: editor.isActive("heading", { level: 2 }),
      onClick: () => editor.chain().focus().toggleHeading({ level: 2 }).run(),
    },
    {
      label: "Título 3",
      icon: Heading3,
      active: editor.isActive("heading", { level: 3 }),
      onClick: () => editor.chain().focus().toggleHeading({ level: 3 }).run(),
    },
    {
      label: "Negrito",
      icon: Bold,
      active: editor.isActive("bold"),
      onClick: () => editor.chain().focus().toggleBold().run(),
    },
    {
      label: "Itálico",
      icon: Italic,
      active: editor.isActive("italic"),
      onClick: () => editor.chain().focus().toggleItalic().run(),
    },
    {
      label: "Sublinhado",
      icon: UnderlineIcon,
      active: editor.isActive("underline"),
      onClick: () => editor.chain().focus().toggleUnderline().run(),
    },
    {
      label: "Destaque",
      icon: Highlighter,
      active: editor.isActive("highlight"),
      onClick: () => editor.chain().focus().toggleHighlight().run(),
    },
    {
      label: "Lista",
      icon: List,
      active: editor.isActive("bulletList"),
      onClick: () => editor.chain().focus().toggleBulletList().run(),
    },
    {
      label: "Lista numerada",
      icon: ListOrdered,
      active: editor.isActive("orderedList"),
      onClick: () => editor.chain().focus().toggleOrderedList().run(),
    },
    {
      label: "Citação em bloco",
      icon: Quote,
      active: editor.isActive("blockquote"),
      onClick: () => editor.chain().focus().toggleBlockquote().run(),
    },
    {
      label: "Inserir tabela 3x3",
      icon: TableIcon,
      active: editor.isActive("table"),
      onClick: () =>
        editor
          .chain()
          .focus()
          .insertTable({ rows: 3, cols: 3, withHeaderRow: true })
          .run(),
    },
  ];

  return (
    <div className="rounded-lg border border-border bg-card shadow-sm overflow-hidden">
      <div className="flex flex-wrap items-center gap-1 border-b border-border bg-secondary/40 px-3 py-2">
        {toolbarButtons.map((btn) => (
          <Button
            key={btn.label}
            type="button"
            variant="ghost"
            size="icon"
            title={btn.label}
            aria-label={btn.label}
            onClick={btn.onClick}
            className={cn(
              "h-8 w-8",
              btn.active && "bg-primary/15 text-primary hover:bg-primary/20"
            )}
          >
            <btn.icon className="h-4 w-4" />
          </Button>
        ))}

        <div className="ml-auto flex items-center gap-1">
          <Button
            type="button"
            variant="ghost"
            size="icon"
            className="h-8 w-8"
            title="Desfazer"
            disabled={!editor.can().undo()}
            onClick={() => editor.chain().focus().undo().run()}
          >
            <Undo2 className="h-4 w-4" />
          </Button>
          <Button
            type="button"
            variant="ghost"
            size="icon"
            className="h-8 w-8"
            title="Refazer"
            disabled={!editor.can().redo()}
            onClick={() => editor.chain().focus().redo().run()}
          >
            <Redo2 className="h-4 w-4" />
          </Button>
        </div>
      </div>

      <div className="academic-editor p-6 sm:p-8">
        <EditorContent editor={editor} />
      </div>
    </div>
  );
}
