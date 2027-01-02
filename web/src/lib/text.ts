import type { Mock, Mode, Overview, Route, State, Task } from "./types.ts";

/** `backend/controllers/order.js::create` → name `create`, file `order.js`. */
export function split(id: string): { path: string; name: string; file: string } {
  const [path = "", name = ""] = id.split("::");
  return { path, name, file: path.split("/").pop() ?? path };
}

/** `page.tsx` says nothing in a project with 13 of them, so it becomes `faculty/[id]/page.tsx`. */
export function short(path: string): string {
  const parts = path.split("/");
  let from = parts.length - 1;
  if (!/^(page|route|layout|index|main|__init__|views|models|urls|routes)\.\w+$/.test(parts[from] ?? "")) return parts[from] ?? path;
  do from--;
  while (from > 0 && /^[[(]/.test(parts[from] ?? ""));
  return parts.slice(Math.max(from, 0)).join("/");
}

export const LONGEST_ANSWER = 3000; // characters. The server refuses more

export const isRoute = (id: string) => id.startsWith("route::");
export const count = (number: number, one: string, many = `${one}s`) => `${number.toLocaleString("en")} ${number === 1 ? one : many}`;

export function list(names: string[], most = 4): string {
  const shown = names.length > most ? [...names.slice(0, most - 1), `${names.length - most + 1} more`] : names;
  return shown.length < 2 ? (shown[0] ?? "") : `${shown.slice(0, -1).join(", ")} and ${shown.at(-1)}`;
}

export const WORKING: Record<State, string> = {
  waiting: "Waiting for its turn",
  downloading: "Downloading from GitHub",
  analyzing: "Reading the code",
  ready: "",
  failed: "",
};

const LANGUAGES: Record<string, string> = {
  javascript: "JavaScript",
  typescript: "TypeScript",
  python: "Python",
  java: "Java",
  tsx: "TypeScript",
};
const FRAMEWORKS: Record<string, string> = {
  express: "Express",
  fastify: "Fastify",
  flask: "Flask",
  fastapi: "FastAPI",
  django: "Django",
  spring: "Spring",
  nextjs: "Next.js",
  next: "Next.js",
  nest: "NestJS",
};
export const language = (name: string) => LANGUAGES[name] ?? name;
export const framework = (name: string) => FRAMEWORKS[name] ?? name;

/** Two or three sentences about the whole project, made only from counted facts. */
export function summarize({ summary, routes, models, guide }: Overview): string {
  const languages = Object.entries(summary.languages)
    .sort((a, b) => b[1] - a[1])
    .map(([name]) => language(name));
  const parts = [
    `This project is written in ${list([...new Set(languages)])}: ${count(summary.files, "file")} with ${count(summary.functions, "function")}.`,
  ];
  if (guide?.screens.length) parts.push(`Visitors can open ${count(guide.screens.length, "page")}.`);
  if (routes.length) {
    const server = summary.frameworks.length ? ` in ${list(summary.frameworks.map(framework))}` : "";
    const guarded = routes.filter((route) => route.guards.length).length;
    parts.push(
      `Its server answers ${count(routes.length, "request")}${server}${guarded ? `, and checks run before ${guarded} of them` : ""}.`,
    );
  }
  if (models.length)
    parts.push(
      `It keeps its data in ${list(
        models.map((model) => model.name),
        5,
      )}.`,
    );
  return parts.join(" ");
}

export const SKILLS: Record<string, { name: string; about: string }> = {
  architecture: { name: "Architecture", about: "What is behind a page or a request" },
  api: { name: "Routes", about: "Which function answers which request" },
  security: { name: "Security", about: "Which checks run, and what happens without them" },
  data: { name: "Data", about: "What is read and changed, and where" },
  debugging: { name: "Debugging", about: "What breaks when a line changes" },
  change: { name: "Changes", about: "What depends on a function" },
  decisions: { name: "Decisions", about: "Why you chose this and not something else" },
  technology: { name: "Technologies", about: "How the tools that you used work" },
  ideas: { name: "Ideas", about: "The ideas behind your project, such as indexes and sessions" },
  design: { name: "System design", about: "A million users, failures, limits" },
  introduction: { name: "Introduction", about: "Your project in two minutes" },
};
export const skill = (name: string) => SKILLS[name]?.name ?? name;

export const MODES: Record<Mode, { name: string; about: string; count: number }> = {
  quiz: { name: "Quiz", about: "Choose, or put steps in order. Checked at once.", count: 10 },
  open: { name: "Explain your code", about: "Explain pages, requests, changes and decisions in your own words.", count: 3 },
  interview: { name: "Real conditions", about: "A bit of everything, with a clock. Feedback comes only at the end.", count: 5 },
  weak: { name: "Weak and due", about: "Questions that you got wrong, or that are due again.", count: 10 },
  technology: { name: "Technologies", about: "How the tools in your project work, and what they cost.", count: 4 },
  ideas: { name: "Ideas", about: "The ideas behind your project, explained in your own words.", count: 3 },
  design: { name: "System design", about: "What happens with a million users, and what you would change.", count: 2 },
  introduction: { name: "Introduction", about: "Tell me about this project.", count: 1 },
  "mock-basic": {
    name: "Project discussion",
    about: "What you built, what it is made of, and why. How most interviews begin.",
    count: 4,
  },
  "mock-technical": {
    name: "Technical interview",
    about: "Requests, pages, tools and a first design question, from easy to hard.",
    count: 5,
  },
  "mock-deep": { name: "Deep dive", about: "Single functions, what breaks when they change, and the ideas behind them.", count: 5 },
  "mock-scenario": { name: "What if …", about: "A check is missing, a million users come, a part fails. What happens then?", count: 4 },
};
export const MOCKS: Mock[] = ["mock-basic", "mock-technical", "mock-deep", "mock-scenario"];
/** These end with a summary. */
export const isInterview = (mode?: Mode) => mode === "interview" || MOCKS.some((mock) => mock === mode);

export function task({ kind, count: number }: Task): { text: string; mode?: Mode; count: number } {
  switch (kind) {
    case "read":
      return { text: "Read the overview and the main requests", count: number };
    case "introduction":
      return { text: "Practise your introduction aloud", mode: "introduction", count: 1 };
    case "weak":
      return { text: `Repeat up to ${count(number, "weak or due question")}`, mode: "weak", count: number };
    case "quiz":
      return { text: `Answer ${count(number, "new quiz question")}`, mode: "quiz", count: number };
    case "open":
      return { text: `Explain ${count(number, "piece")} of your code in writing`, mode: "open", count: number };
    case "interview":
      return { text: "Do one mock interview", mode: "interview", count: 5 };
  }
}

export const FOCUS = { learn: "Learn", deepen: "Go deeper", rehearse: "Rehearse", today: "Today" } as const;

export function day(text: string, today = new Date()): string {
  const date = new Date(`${text}T12:00:00`);
  const away = Math.round((date.getTime() - new Date(today.getFullYear(), today.getMonth(), today.getDate(), 12).getTime()) / 86_400_000);
  if (away === 0) return "Today";
  if (away === 1) return "Tomorrow";
  return date.toLocaleDateString("en", { weekday: "short", day: "numeric", month: "short" });
}

/** The local date, not the one in Greenwich. */
export function today(now = new Date()): string {
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
}

/** Routes that belong together: `/api/orders/:id` → `orders`. */
export function area(route: Route): string {
  const parts = route.pattern.split("/").filter((part) => part && !/^(api|v\d+)$/i.test(part) && !/[:{<*[]/.test(part));
  return parts[0] ?? "/";
}

/** `code` in texts of the analyzer is written between backticks. */
export function pieces(text: string): { code: boolean; text: string }[] {
  return text
    .split("`")
    .map((part, index) => ({ code: index % 2 === 1, text: part }))
    .filter((part) => part.text);
}

export type Piece = { kind: "plain" | "code" | "italic"; text: string } | { kind: "bold"; inside: Piece[] };

/** "So" becomes “so”. In code between backticks, nothing changes. */
export const curly = (text: string) =>
  text
    .split("`")
    .map((part, index) => (index % 2 ? part : part.replace(/(^|[\s([–—*])"(?=\S|$)/g, "$1“").replaceAll('"', "”")))
    .join("`");

/** Texts of the course also use **bold** and *italic*. In code between backticks, a star stays a star. */
export function marks(raw: string): Piece[] {
  const text = curly(raw);
  const found: Piece[] = [];
  let from = 0;
  for (const match of text.matchAll(/`([^`]+)`|\*\*(\S(?:.*?\S)?)\*\*|\*([^\s*](?:[^*`]*[^\s*`])?)\*/g)) {
    if (match.index > from) found.push({ kind: "plain", text: text.slice(from, match.index) });
    const [whole, code, bold, italic] = match;
    if (bold) found.push({ kind: "bold", inside: marks(bold) });
    else found.push(code ? { kind: "code", text: code } : { kind: "italic", text: italic ?? "" });
    from = match.index + whole.length;
  }
  if (from < text.length) found.push({ kind: "plain", text: text.slice(from) });
  return found;
}

export const LEVELS = ["", "Beginner", "Intermediate", "Advanced"];

/** 95 → "1:35 minutes" */
export const spoken = (seconds: number) =>
  seconds < 60 ? `${seconds} seconds` : `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")} minutes`;
