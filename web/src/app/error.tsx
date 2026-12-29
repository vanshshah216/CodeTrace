"use client";

import { Button } from "@/components/ui";

export default function Broken({ reset }: { reset: () => void }) {
  return (
    <main id="main" className="mx-auto grid min-h-dvh max-w-xl content-center gap-4 px-5">
      <h1 className="text-4xl">This page has a fault</h1>
      <p className="text-soft">Nothing of your work is lost. Try the page again. If it keeps happening, reload it.</p>
      <div>
        <Button look="main" onClick={reset}>
          Try again
        </Button>
      </div>
    </main>
  );
}
