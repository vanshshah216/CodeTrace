import type { Learned, Lesson, Lessons } from "./types.ts";

export type Row = { lesson: Lesson; learned?: Learned };

/** The lessons of each group: first what the project uses, then what is good to know next. The others come in `rest`. */
export function arrange({ groups, ideas }: Lessons, learned: Learned[]) {
  const known = new Map(learned.map((one) => [one.id, one]));
  const rows: Row[] = ideas.map((lesson) => ({ lesson, learned: known.get(lesson.id) }));
  const of = (group: string, state: Learned["state"]) => rows.filter((row) => row.lesson.group === group && row.learned?.state === state);
  return {
    groups: groups
      .map((group) => ({ ...group, rows: [...of(group.id, "found"), ...of(group.id, "next")] }))
      .filter((group) => group.rows.length),
    rest: rows.filter((row) => !row.learned),
  };
}

export type Word = { word: string; meaning: string; lesson: Lesson };

/** Every explained word, from A to Z. */
export function words(ideas: Lesson[]): Word[] {
  return ideas
    .flatMap((lesson) => Object.entries(lesson.words).map(([word, meaning]) => ({ word, meaning, lesson })))
    .sort((a, b) => a.word.localeCompare(b.word, "en", { sensitivity: "base" }));
}

/** Words that begin with the text come first, then lessons that talk about it. */
export function find(ideas: Lesson[], text: string): { words: Word[]; lessons: Lesson[] } {
  const wanted = text.trim().toLowerCase();
  if (!wanted) return { words: [], lessons: [] };
  const rank = (name: string) => (name.toLowerCase().startsWith(wanted) ? 0 : 1);
  const inText = (parts: string[]) => parts.join(" ").replaceAll("`", "").toLowerCase().includes(wanted);
  return {
    words: words(ideas)
      .filter(({ word }) => word.toLowerCase().includes(wanted))
      .sort((a, b) => rank(a.word) - rank(b.word)),
    lessons: ideas
      .filter((one) => inText([one.title, one.gist, ...one.text, ...one.steps, ...Object.keys(one.words)]))
      .sort((a, b) => Number(inText([b.title, b.gist])) - Number(inText([a.title, a.gist]))),
  };
}

// --- rough numbers, as people calculate them in an interview ---

export const PEAK = 5; // times the average, at the busiest time of the day
export const DAY = 100_000; // seconds, rounded up from 86,400

export type Load = { people: number; requests: number; reads: number; entries: number; bytes: number };

export function calculate({ people, requests, reads, entries, bytes }: Load) {
  const day = people * requests;
  const second = day / DAY;
  const peak = second * PEAK;
  return { day, second, peak, database: peak * reads, year: people * entries * bytes * 365 };
}

/** Two digits are enough: 1,157,407 is about 1.2 million. */
export function rough(number: number): string {
  if (number <= 0) return "0";
  if (number < 1) return "less than 1";
  const size = 10 ** (Math.floor(Math.log10(number)) - 1);
  const value = Math.round(number / size) * size;
  if (value >= 1e9) return `${Number((value / 1e9).toPrecision(2)).toLocaleString("en")} billion`;
  if (value >= 1e6) return `${Number((value / 1e6).toPrecision(2)).toLocaleString("en")} million`;
  return (value < 10 ? Math.round(value) : value).toLocaleString("en", { maximumFractionDigits: 0 });
}

export function space(bytes: number): string {
  const units = ["bytes", "KB", "MB", "GB", "TB", "PB"];
  const step = Math.min(units.length - 1, Math.max(0, Math.floor(Math.log10(Math.max(bytes, 1)) / 3)));
  return `${rough(bytes / 1000 ** step)} ${units[step]}`;
}

/** What this usually means. Real numbers come only from measuring. */
export function advice(peak: number): string {
  if (peak < 100) return "One ordinary server is usually enough. Look at slow queries before you think about more machines.";
  if (peak < 1000)
    return "This is still small. A few copies of the server behind a load balancer are often enough, also in case one of them stops. The database needs indexes.";
  if (peak < 10_000)
    return "Now you need several copies of the server, a cache for what is read often, and probably copies of the database for reading.";
  return "One database can't write all this any more. The data has to be split between several databases, and slow work goes into queues.";
}
