import type { ReactNode } from "react";
import { Private } from "@/components/session";

export default function PracticeLayout({ children }: { children: ReactNode }) {
  return <Private>{children}</Private>;
}
