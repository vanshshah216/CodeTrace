import type { ReactNode } from "react";
import { ProjectShell } from "@/components/project";

export default async function ProjectLayout({ children, params }: { children: ReactNode; params: Promise<{ id: string }> }) {
  return <ProjectShell id={(await params).id}>{children}</ProjectShell>;
}
