import type { Metadata } from "next";
import { ImportForm } from "@/components/import-form";
import { TopBar } from "@/components/session";
import { Card, PageTitle } from "@/components/ui";

export const metadata: Metadata = { title: "Import a project" };

export default function NewProject() {
  return (
    <>
      <TopBar />
      <main id="main" className="mx-auto max-w-xl px-5 py-10">
        <PageTitle title="Import a project">
          CodeTrace reads the code without running it. Projects in JavaScript, TypeScript, Python and Java work best.
        </PageTitle>
        <Card>
          <ImportForm />
        </Card>
      </main>
    </>
  );
}
