/** What the API returns. */

export type Place = { path: string; line: number; text: string };
export type State = "waiting" | "downloading" | "analyzing" | "ready" | "failed";

export type Summary = {
  files: number;
  tests: number;
  lines: number;
  functions: number;
  routes: number;
  requests: number;
  matched: number;
  database: number;
  languages: Record<string, number>;
  frameworks: string[];
};

export type ProjectHead = {
  id: string;
  name: string;
  source: "github" | "zip";
  url: string;
  state: State;
  error: string;
  ai_allowed: boolean;
  created: string;
  summary: Summary | null;
};

export type Technology = {
  name: string;
  purpose: string;
  files: number;
  evidence: Place[];
  what: string;
  why: string;
  cost: string;
  instead: string;
  docs: string;
};

export type DataUse = { action: "read" | "write" | "delete" | "query"; target: string; path: string; line: number; by: string };
export type Sender = { id: string; path: string; line: number; confidence: string; screens: string[] };
export type Route = {
  id: string;
  method: string;
  pattern: string;
  path: string;
  line: number;
  framework: string;
  confidence: string;
  handler: string | null;
  gaps: number;
  senders: Sender[];
  guards: string[];
  steps: { id: string; depth: number; path: string; line: number }[];
  data: DataUse[];
};

export type Model = { name: string; read: number; write: number; delete: number; query: number; functions: string[] };
export type Finding = { kind: string; text: string; ask: string; evidence: Place[] };

export type Section = { id: string; title: string; text: string[]; evidence: Place[]; skill: string };
export type Screen = {
  address: string;
  also: string[];
  component: string;
  path: string;
  line: number;
  shows: string[];
  reads: string[];
  changes: string[];
  sends: string[];
};
/** The explanation of the whole project. Made only from what the analyzer proved. */
export type Guide = {
  about: Place | null;
  story: Section[];
  example: { kind: "request" | "page"; name: string; about: string; steps: { text: string; evidence: Place[] }[] } | null;
  screens: Screen[];
  commands: { run: string; folder: string; does: string }[];
  settings: { name: string; places: Place[] }[];
  parts: { name: string; about: string; total: number; files: { path: string; text: string }[] }[];
  first: Place[];
};

/** What the project has to do with a lesson. `next`: it isn't used, but good to know. */
export type Learned = { id: string; state: "found" | "next"; text: string[]; evidence: Place[] };
type By = { kind: "request" | "page"; name: string };
export type Design = {
  things: { name: string; read: By[]; changed: By[] }[];
  parts: { id: string; name: string; text: string; fails: string; grows: string; idea: string; evidence: Place[] }[];
  tight: { title: string; text: string; better: string; idea: string; evidence: Place[] }[];
  busiest: { page: string; reads: string[]; requests: number; evidence: Place[] } | null;
};

/** The same for every project. */
export type Lesson = {
  id: string;
  group: string;
  title: string;
  gist: string;
  text: string[];
  steps: string[];
  cost: string;
  mistakes: string[];
  when: string;
  words: Record<string, string>;
  docs: { title: string; url: string };
  ask: { prompt: string; points: string[] }[];
  flow?: string[];
  code?: string;
};
export type Lessons = { groups: { id: string; title: string; text: string }[]; ideas: Lesson[] };

export type Overview = {
  summary: Summary;
  technologies: Technology[];
  routes: Route[];
  models: Model[];
  findings: Finding[];
  guide?: Guide; // missing in projects from before this existed
  learn?: { ideas: Learned[]; design: Design }; // this too
  seconds: number;
};

export type Project = Omit<ProjectHead, "summary"> & { overview: Overview | null; questions: { quiz?: number; open?: number } };

export type FileHead = { path: string; language: string; lines: number; test: boolean; symbols: number };
export type CodeSymbol = {
  id: string;
  name: string;
  kind: string;
  line: number;
  end: number;
  uses: { id: string; kind: string; line: number }[];
  used_by: { id: string; kind: string; line: number }[];
  data: { action: string; target: string; line: number }[];
};
/** One line of code in plain words. */
export type Step = { line: number; text: string; ideas: string[] };
export type CodeFile = Omit<FileHead, "symbols"> & { text: string; symbols: CodeSymbol[]; steps: Step[] };

export type Mock = "mock-basic" | "mock-technical" | "mock-deep" | "mock-scenario";
export type Mode = Mock | "quiz" | "open" | "interview" | "design" | "technology" | "ideas" | "introduction" | "weak";
export type Verdict = "stated" | "contradicted" | "missing" | "can't tell";
export type Mark = { verdict: Verdict; quote: string; problem: string; hinted: boolean; disputed: boolean };
export type Fact = { text: string; evidence: Place[] };

export type Answer = {
  id: string;
  question_id: string;
  form: "quiz" | "open";
  kind: string;
  skill: string;
  level: number;
  prompt: string;
  state: "asked" | "grading" | "follow-up" | "self" | "done" | "failed";
  given: { choice?: number[]; text?: string } | null;
  right: boolean | null;
  score: number | null;
  marked_by: string;
  error: string;
  // Quiz
  type?: "single" | "multi" | "order";
  options?: string[];
  code?: string;
  answer?: number[];
  text?: string;
  evidence?: Place[];
  disputed?: boolean;
  // Written answers
  follow_ups?: { text: string; reply: string | null }[];
  facts?: Fact[];
  marks?: Mark[] | null;
  explainable?: boolean;
  better?: Better | null;
};

export type Practice = {
  id: string;
  mode: Mode;
  created: string;
  project: { id: string; name: string; ai_allowed: boolean };
  answers: Answer[];
};

export type Explanation = {
  waiting?: boolean;
  error?: string;
  sentences?: { text: string; lines: Place[] }[];
  dropped?: number;
  service?: string;
};

export type Covered = { name: string; total: number; defended: number; weak: number; new: number; due: number };
export type Progress = {
  total: Covered;
  skills: Covered[];
  files: Covered[];
  routes: Covered[];
  days: { day: string; answers: number; right: number }[];
  practices: { id: string; mode: Mode; created: string; questions: number; done: number }[];
};

export type Task = { kind: "read" | "introduction" | "weak" | "quiz" | "open" | "interview"; count: number };
export type Plan = {
  interview: string | null;
  minutes: number | null;
  answered_today?: number;
  days: { day: string; focus: "learn" | "deepen" | "rehearse" | "today"; tasks: Task[] }[];
};

export type Decision = { topic: string; reason: string; option: string; drawback: string; updated?: string };
export type Claim = { line: string; notes: { name: string; kind: "found" | "missing" | "unknown" | "number"; text: string }[] };
/** `ai` is the person's own service, or the one that this server offers to everybody, with a `share` of requests a day. */
export type Me = { name: string; ai: string | null; own_ai: boolean; share: number; ollama: boolean };

// --- the course ---

/** How sure a statement is: proven by the code, written by the author, general knowledge, a possible improvement, or only known by the author. */
export type Basis = "code" | "words" | "general" | "better" | "you" | "ai" | "unsure" | "check" | "note";
type Linked = { id: string; title: string; text: string };
type Head = { title: string; basis: Basis; id?: string };
export type Block = Head &
  (
    | { kind: "text" | "example" | "note" | "say"; text: string[] }
    | { kind: "quotes"; quotes: { text: string; path: string; line: number; form: string; heading: string }[] }
    | { kind: "facts"; facts: { text: string; evidence: Place[]; better?: string; idea?: string }[]; after?: string }
    | { kind: "ask"; topic: string; saved: string; text: string[] }
    | { kind: "steps"; steps: string[] }
    | { kind: "list"; items: string[]; tone?: "mistakes" | "remember" }
    | { kind: "table"; head: string[]; rows: string[][]; more?: number; after?: string }
    | { kind: "flow"; nodes: string[] }
    | { kind: "part"; text: string; evidence: Place[]; fails: string; grows: string; idea: string }
    | { kind: "links"; links: Linked[] }
    | { kind: "lines"; path: string; lines: { line: number; code: string; text: string }[]; more: number; after?: string }
    | { kind: "code"; code: string; path?: string; line?: number; more?: number; after?: string }
    | { kind: "words"; words: [string, string][] }
  );

export type Standing = {
  state: "new" | "started" | "again" | "done";
  read: boolean;
  cards: [number, number]; // turned, all
  known: number;
  checks: [number, number]; // answered, all
  right: number;
  answered: number;
  at: string | null;
};
export type CourseLesson = Standing & { id: string; title: string; gist: string; core: boolean; minutes: number };
export type TestResult = {
  total: number;
  answered: number;
  right: number;
  finished: boolean;
  passed: boolean;
  times: number;
  best: number;
  at: string;
};
export type Chapter = {
  id: string;
  title: string;
  gist: string;
  test: boolean;
  lessons: CourseLesson[];
  done: number;
  total: number;
  complete: boolean;
  result: TestResult | null;
};
export type Course = {
  chapters: Chapter[];
  next: { id: string; title: string; state: Standing["state"] } | null;
  lessons: { done: number; total: number };
  cards: { total: number; known: number; again: number };
  checks: { answered: number; right: number };
  weak: { id: string; title: string; right: number; answered: number }[];
};
export type FlashCard = {
  key: string;
  lesson: string;
  front: string;
  back: string;
  state: "new" | "again" | "known";
  title?: string;
  chapter?: string;
};
/** The solution is only there once the question was answered. */
export type Check = {
  key: string;
  lesson: string;
  level: number;
  prompt: string;
  options: string[];
  code?: string;
  answer?: number;
  reasons?: string[];
  evidence?: Place[];
  given?: number | null;
  right?: boolean;
  again?: { id: string; title: string } | null;
};
export type LessonPage = {
  id: string;
  title: string;
  gist: string;
  minutes: number;
  core: boolean;
  standing: Standing;
  chapter: { id: string; title: string; test: boolean; lessons: string[] };
  before: { id: string; title: string } | null;
  after: { id: string; title: string; chapter: string } | null;
  blocks: Block[];
  cards: FlashCard[];
  checks: Check[];
  buttons: { id: string; text: string; ready: boolean }[];
  ai: boolean;
};
export type Talk = {
  id: string;
  question: string;
  form: string;
  state: "waiting" | "done" | "failed";
  reply: { text: string; basis: Basis; names?: string[] }[];
  served_by: string;
  error: string;
};
export type ChapterTest = {
  chapter: { id: string; title: string };
  lessons: { id: string; title: string }[];
  questions: Check[];
  result: TestResult | null;
  again: { id: string; title: string; state: Standing["state"] }[];
};

/** One sentence of a spoken answer. With `topic`, only the author can fill it. */
export type Sentence = { text: string; basis: Basis; topic?: string; evidence: Place[] };
export type Preparation = {
  categories: {
    id: string;
    title: string;
    gist: string;
    questions: { id: string; level: number; prompt: string; gaps: number; ready: boolean | null }[];
  }[];
};
export type Prepared = {
  id: string;
  category: string;
  level: number;
  prompt: string;
  asks: string[];
  concepts: Linked[];
  explain: string[];
  facts: Fact[];
  answer: Sentence[];
  seconds: number;
  gaps: number;
  follow: { question: string; answer: string }[];
  mistakes: string[];
  ready: boolean | null;
  before: { id: string; prompt: string } | null;
  after: { id: string; prompt: string } | null;
};
export type Revision = {
  overview: Sentence[];
  talks: { minutes: number; answer: Sentence[]; seconds: number; gaps: number }[];
  technologies: { name: string; purpose: string; what: string; reason: string; cost: string; lesson: string }[];
  flow: Sentence[];
  decisions: { topic: string; reason: string; option: string; drawback: string }[];
  likely: { id: string; prompt: string; level: number; answer: Sentence[]; seconds: number }[];
  limits: Sentence[];
  ideas: { id: string; title: string; remember: string[] }[];
  hard: FlashCard[];
};

/** What an interview showed. */
/** What an answer left out, or said wrongly. `more` were left away here. */
export type Lost = { prompt: string; facts: string[]; more: number };
export type InterviewSummary = {
  questions: number;
  counted: number;
  right: number;
  score: number | null;
  skills: { skill: string; asked: number; right: number }[];
  strong: { prompt: string; score: number }[];
  missing: Lost[];
  wrong: Lost[];
  prepare: { id: string; title: string; questions: string[] }[];
  level: number;
};
export type Better = { waiting?: boolean; error?: string; answer?: string; good?: string; tip?: string; service?: string };
