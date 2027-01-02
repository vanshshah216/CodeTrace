"use client";

import {
  BookOpen,
  BookText,
  CalendarDays,
  Code,
  FileText,
  Gauge,
  GraduationCap,
  Layers,
  LoaderCircle,
  MessagesSquare,
  Mic,
  Network,
  PanelLeft,
  Route as RouteIcon,
  Scale,
  Swords,
  Timer,
  Trash2,
  Waypoints,
  X,
} from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { createContext, type ReactNode, useContext, useEffect, useState } from "react";
import { TopBar } from "@/components/session";
import { Button, Dialog, LinkButton, Notice, PageTitle, Waiting } from "@/components/ui";
import { api, message, useApi } from "@/lib/api";
import { WORKING } from "@/lib/text";
import type { Overview, Project } from "@/lib/types";

type Ready = Project & { overview: Overview; refresh: () => void };
const Current = createContext<Ready | null>(null);

export function useProject(): Ready {
  const project = useContext(Current);
  if (!project) throw new Error("There is no project here.");
  return project;
}

const PLACES = [
  {
    name: "Learn",
    items: [
      ["", "Overview", Waypoints],
      ["/learn", "Course", GraduationCap],
      ["/cards", "Flashcards", Layers],
      ["/progress", "Progress", Gauge],
      ["/plan", "Plan", CalendarDays],
    ],
  },
  {
    name: "Interview",
    items: [
      ["/prepare", "Preparation", MessagesSquare],
      ["/practice", "Practice", Swords],
      ["/introduction", "Introduction", Mic],
      ["/decisions", "Decisions", Scale],
      ["/resume", "Resume check", FileText],
      ["/revision", "Last-minute revision", Timer],
    ],
  },
  {
    name: "Look it up",
    items: [
      ["/explained", "Whole project", BookText],
      ["/requests", "Requests", RouteIcon],
      ["/code", "Code", Code],
      ["/design", "System design", Network],
      ["/technologies", "Technologies", BookOpen],
    ],
  },
] as const;

function SideMenu({ id, close }: { id: string; close: () => void }) {
  const path = usePathname();
  return (
    <nav aria-label="Project" className="grid gap-6">
      {PLACES.map((group) => (
        <div key={group.name}>
          <h2 className="mb-1.5 px-3 font-sans text-sm font-medium tracking-normal text-soft">{group.name}</h2>
          <ul>
            {group.items.map(([place, name, Icon]) => {
              const address = `/projects/${id}${place}`;
              const here = path === address || (!!place && path.startsWith(`${address}/`));
              return (
                <li key={name}>
                  <Link
                    href={address}
                    onClick={close}
                    aria-current={here ? "page" : undefined}
                    className={`flex min-h-10 items-center gap-3 rounded-lg px-3 ${here ? "bg-sunk font-medium text-ink shadow-[inset_3px_0_var(--marker)]" : "text-soft hover:bg-sunk hover:text-ink"}`}
                  >
                    <Icon className="size-4.5" aria-hidden />
                    {name}
                  </Link>
                </li>
              );
            })}
          </ul>
        </div>
      ))}
    </nav>
  );
}

export function ProjectShell({ id, children }: { id: string; children: ReactNode }) {
  const {
    data: project,
    error,
    mutate,
  } = useApi<Project>(`/projects/${id}`, { refreshInterval: (found) => (found && !["ready", "failed"].includes(found.state) ? 1200 : 0) });
  const [open, setOpen] = useState(false);
  const path = usePathname();
  const width = path.endsWith("/code") ? "max-w-[100rem]" : path.includes("/learn/") ? "max-w-6xl" : "max-w-5xl";
  useEffect(() => {
    if (project) document.title = `${project.name} · CodeTrace`;
  }, [project]);

  if (!project?.overview) {
    return (
      <>
        <TopBar />
        <main id="main" className="mx-auto max-w-xl px-5 py-12">
          {error?.status === 404 ? (
            <PageTitle title="This project doesn't exist">
              It was deleted, or it belongs to another account.
              <div className="mt-5">
                <LinkButton href="/projects">Go to your projects</LinkButton>
              </div>
            </PageTitle>
          ) : project ? (
            <Importing project={project} />
          ) : (
            <Waiting error={error} retry={() => mutate()} />
          )}
        </main>
      </>
    );
  }
  return (
    <Current.Provider value={{ ...project, overview: project.overview, refresh: () => mutate() }}>
      <TopBar>
        <button
          type="button"
          onClick={() => setOpen(!open)}
          aria-expanded={open}
          aria-label="Project menu"
          className="-ml-2 grid size-10 place-items-center rounded-lg text-soft hover:bg-sunk hover:text-ink lg:hidden"
        >
          {open ? <X className="size-5" aria-hidden /> : <PanelLeft className="size-5" aria-hidden />}
        </button>
      </TopBar>
      <div className="lg:grid lg:grid-cols-[15rem_minmax(0,1fr)]">
        <aside
          className={`${open ? "block" : "hidden"} fixed inset-x-0 top-14 bottom-0 z-10 overflow-y-auto border-line bg-page px-3 py-5 lg:sticky lg:block lg:h-[calc(100dvh-3.5rem)] lg:border-r`}
        >
          <p className="mb-5 truncate px-3 font-display text-lg font-semibold" title={project.name}>
            {project.name}
          </p>
          <SideMenu id={id} close={() => setOpen(false)} />
        </aside>
        <main id="main" className="min-w-0 px-4 py-8 sm:px-8 lg:px-10">
          <div className={`mx-auto ${width}`}>{children}</div>
        </main>
      </div>
    </Current.Provider>
  );
}

function Importing({ project }: { project: Project }) {
  if (project.state === "failed") {
    return (
      <>
        <PageTitle title={`${project.name} couldn't be imported`} />
        <Notice tone="bad">{project.error}</Notice>
        <div className="mt-5 flex gap-3">
          <LinkButton href="/projects/new" look="main">
            Try another import
          </LinkButton>
          <DeleteProject project={project} />
        </div>
      </>
    );
  }
  const steps = [...(project.source === "github" ? (["downloading"] as const) : []), "waiting", "analyzing"] as const;
  return (
    <>
      <PageTitle title={`Importing ${project.name}`}>
        Most projects take a few seconds, very large ones up to five minutes. You can leave this page.
      </PageTitle>
      <ol className="grid gap-3" aria-live="polite">
        {steps.map((step) => (
          <li
            key={step}
            className={`flex items-center gap-3 rounded-box border border-line px-4 py-3 ${project.state === step ? "bg-card" : "text-soft"}`}
          >
            <LoaderCircle className={`size-5 ${project.state === step ? "animate-spin" : "opacity-0"}`} aria-hidden />
            {WORKING[step]}
          </li>
        ))}
      </ol>
    </>
  );
}

/** For projects from before a new kind of explanation existed. The uploaded file isn't kept. */
export function ImportAgain({ children }: { children: ReactNode }) {
  const project = useProject();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const router = useRouter();
  async function again() {
    setBusy(true);
    setError("");
    try {
      const { id } = await api<{ id: string }>("POST", "/projects/github", { url: project.url });
      router.push(`/projects/${id}`);
    } catch (problem) {
      setError(message(problem));
      setBusy(false);
    }
  }
  return (
    <Notice className="mb-8 max-w-3xl">
      <p>
        {project.name} was imported before CodeTrace could do this. Import it once more to see {children}. This one and your answers stay
        until you delete them.
      </p>
      <div className="mt-3">
        {project.source === "github" ? (
          <Button look="main" busy={busy} onClick={again}>
            Import it again from GitHub
          </Button>
        ) : (
          <LinkButton href="/projects/new" look="main">
            Upload it again
          </LinkButton>
        )}
      </div>
      {error && <p className="mt-3 text-bad">{error}</p>}
    </Notice>
  );
}

export function DeleteProject({ project }: { project: { id: string; name: string } }) {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const router = useRouter();
  async function remove() {
    setBusy(true);
    try {
      await api("DELETE", `/projects/${project.id}`);
      router.replace("/projects");
    } catch (problem) {
      setError(message(problem));
      setBusy(false);
    }
  }
  return (
    <>
      <Button look="danger" onClick={() => setOpen(true)}>
        <Trash2 className="size-4" aria-hidden /> Delete project
      </Button>
      <Dialog open={open} onClose={() => setOpen(false)} title={`Delete ${project.name}?`}>
        <p>The project, its questions and all your answers about it are deleted. This can't be undone.</p>
        {error && (
          <Notice tone="bad" className="mt-4">
            {error}
          </Notice>
        )}
        <div className="mt-6 flex justify-end gap-3">
          <Button onClick={() => setOpen(false)}>Keep it</Button>
          <Button look="danger" busy={busy} onClick={remove}>
            Delete project
          </Button>
        </div>
      </Dialog>
    </>
  );
}
