import {
  BookMarked,
  Bot,
  ClipboardList,
  FileDown,
  FileEdit,
  Library,
  StickyNote,
} from "lucide-react";
import { NavLink } from "react-router-dom";

import { cn } from "@/lib/utils";

interface ProjectSubNavProps {
  projectId: string;
}

export function ProjectSubNav({ projectId }: ProjectSubNavProps) {
  const items = [
    {
      to: `/projetos/${projectId}`,
      label: "Planejamento",
      icon: ClipboardList,
      end: true,
    },
    {
      to: `/projetos/${projectId}/documento-mestre`,
      label: "Documento Mestre",
      icon: FileEdit,
      end: false,
    },
    {
      to: `/projetos/${projectId}/biblioteca`,
      label: "Biblioteca",
      icon: Library,
      end: false,
    },
    {
      to: `/projetos/${projectId}/fichamentos`,
      label: "Fichamentos",
      icon: StickyNote,
      end: false,
    },
    {
      to: `/projetos/${projectId}/referencias`,
      label: "Referências",
      icon: BookMarked,
      end: false,
    },
    {
      to: `/projetos/${projectId}/assistente-ia`,
      label: "Assistente IA",
      icon: Bot,
      end: false,
    },
    {
      to: `/projetos/${projectId}/exportacao`,
      label: "Exportação",
      icon: FileDown,
      end: false,
    },
  ];

  return (
    <nav
      className="flex flex-wrap items-center gap-1 rounded-lg border border-border bg-card p-1"
      aria-label="Navegação do projeto"
    >
      {items.map((item) => (
        <NavLink
          key={item.to}
          to={item.to}
          end={item.end}
          className={({ isActive }) =>
            cn(
              "inline-flex items-center gap-2 rounded-md px-3 py-1.5 text-xs sm:text-sm font-medium transition-colors",
              isActive
                ? "bg-primary text-primary-foreground"
                : "text-muted-foreground hover:bg-secondary hover:text-foreground"
            )
          }
        >
          <item.icon className="h-4 w-4" />
          <span>{item.label}</span>
        </NavLink>
      ))}
    </nav>
  );
}
