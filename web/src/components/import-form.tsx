"use client";

import { FileArchive } from "lucide-react";
import { useRouter } from "next/navigation";
import { type FormEvent, useId, useState } from "react";
import { Button, Field, inputLook, Notice } from "@/components/ui";
import { api, message } from "@/lib/api";

const MOST = 50_000_000;

export function ImportForm() {
  const [busy, setBusy] = useState<"link" | "file" | null>(null);
  const [error, setError] = useState("");
  const [over, setOver] = useState(false);
  const router = useRouter();
  const input = useId();

  async function run(what: "link" | "file", work: () => Promise<{ id: string }>) {
    setBusy(what);
    setError("");
    try {
      router.push(`/projects/${(await work()).id}`);
    } catch (problem) {
      setError(message(problem));
      setBusy(null);
    }
  }

  function link(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const url = String(new FormData(event.currentTarget).get("url")).trim();
    run("link", () => api("POST", "/projects/github", { url: /^github\.com\//i.test(url) ? `https://${url}` : url }));
  }

  function file(chosen: File | undefined) {
    if (!chosen) return;
    if (!/\.zip$/i.test(chosen.name))
      return setError("Please choose a ZIP file. On Windows: right-click the folder, then “Compress to ZIP file”.");
    if (chosen.size > MOST) return setError("This ZIP is larger than 50 MB. Leave out `node_modules`, builds and videos, and try again.");
    run("file", () => api("POST", `/projects/upload?name=${encodeURIComponent(chosen.name.slice(0, 80))}`, chosen));
  }

  return (
    <div className="grid gap-6">
      <form onSubmit={link}>
        <Field label="Public GitHub repository" hint="The newest version of the main branch is used.">
          {(id, hint) => (
            <div className="flex flex-wrap gap-2 sm:flex-nowrap">
              <input
                id={id}
                aria-describedby={hint}
                name="url"
                required
                maxLength={300}
                placeholder="https://github.com/name/project"
                autoCapitalize="none"
                spellCheck={false}
                className={inputLook}
              />
              <Button look="main" type="submit" busy={busy === "link"} disabled={!!busy} className="min-h-11 shrink-0">
                Import
              </Button>
            </div>
          )}
        </Field>
      </form>
      <div className="flex items-center gap-4 text-sm text-soft before:h-px before:flex-1 before:bg-line after:h-px after:flex-1 after:bg-line">
        or
      </div>
      <div>
        <input
          id={input}
          type="file"
          accept=".zip,application/zip"
          className="peer sr-only"
          disabled={!!busy}
          onChange={(event) => file(event.target.files?.[0])}
        />
        <label
          htmlFor={input}
          onDragOver={(event) => {
            event.preventDefault();
            setOver(true);
          }}
          onDragLeave={() => setOver(false)}
          onDrop={(event) => {
            event.preventDefault();
            setOver(false);
            if (!busy) file(event.dataTransfer.files[0]);
          }}
          className={`grid cursor-pointer place-items-center gap-1 rounded-box border border-dashed px-4 py-8 text-center transition-colors peer-focus-visible:outline-2 peer-focus-visible:outline-link ${over ? "border-ink bg-marked" : "border-soft/60 hover:border-ink"}`}
        >
          <FileArchive className="size-6 text-soft" aria-hidden />
          <span className="font-medium">{busy === "file" ? "Uploading…" : "Choose a ZIP file, or drop it here"}</span>
          <span className="text-sm text-soft">Up to 50 MB. Leave out node_modules.</span>
        </label>
      </div>
      {error && <Notice tone="bad">{error}</Notice>}
      <p className="text-sm text-soft">
        Passwords and keys in your code are removed before anything is stored. The ZIP itself is deleted after reading. Nothing is sent to
        an AI unless you allow it.
      </p>
    </div>
  );
}
