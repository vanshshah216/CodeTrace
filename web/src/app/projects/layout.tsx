import type { ReactNode } from "react";
import { Private } from "@/components/session";

export default function ProjectsLayout({ children }: { children: ReactNode }) {
  return <Private>{children}</Private>;
}
