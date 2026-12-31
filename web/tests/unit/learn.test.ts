import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { advice, arrange, calculate, find, rough, space, words } from "../../src/lib/learn.ts";
import { MODES, SKILLS } from "../../src/lib/text.ts";
import type { Learned, Lessons } from "../../src/lib/types.ts";

const raw = JSON.parse(readFileSync(new URL("../../../analyzer/src/codetrace/ideas.json", import.meta.url), "utf-8"));
const lessons: Lessons = {
  groups: raw.groups.map(([id, title, text]: string[]) => ({ id, title, text })),
  ideas: raw.ideas,
};
const learned = (id: string, state: Learned["state"]): Learned => ({ id, state, text: ["x"], evidence: [] });

test("what the project uses comes first, and no lesson is lost", () => {
  const { groups, rest } = arrange(lessons, [learned("indexes", "next"), learned("orm", "found"), learned("async", "found")]);
  assert.deepEqual(
    groups.map((group) => [group.id, group.rows.map((row) => row.lesson.id)]),
    [
      ["code", ["async"]],
      ["data", ["orm", "indexes"]],
    ],
  );
  assert.equal(rest.length, lessons.ideas.length - 3);
  assert.equal(arrange(lessons, []).rest.length, lessons.ideas.length);
});

test("a word is found, and the exact one comes first", () => {
  const found = find(lessons.ideas, " Index ");
  assert.equal(found.words[0]?.word, "index");
  assert.ok(found.lessons.some((lesson) => lesson.id === "indexes"));
  assert.deepEqual(find(lessons.ideas, "  "), { words: [], lessons: [] });
  assert.deepEqual(find(lessons.ideas, "qqqq"), { words: [], lessons: [] });
  const all = words(lessons.ideas).map((one) => one.word.toLowerCase());
  assert.ok(all.length > 150 && all.indexOf("cookie") < all.indexOf("transaction"));
});

test("rough numbers as in an interview", () => {
  const load = calculate({ people: 100_000, requests: 20, reads: 2, entries: 1, bytes: 2000 });
  assert.deepEqual(load, { day: 2_000_000, second: 20, peak: 100, database: 200, year: 73_000_000_000 });
  assert.deepEqual([0, 0.4, 1, 7.4, 23, 1157, 99_960, 1_157_407, 20_000_000, 2_340_000_000].map(rough), [
    "0",
    "less than 1",
    "1",
    "7",
    "23",
    "1,200",
    "100,000",
    "1.2 million",
    "20 million",
    "2.3 billion",
  ]);
  assert.deepEqual([200, 2000, 300_000, load.year, 4e18].map(space), ["200 bytes", "2 KB", "300 KB", "73 GB", "4,000 PB"]);
  assert.equal(new Set([1, 500, 5000, 50_000].map(advice)).size, 4);
});

test("every skill and mode of the server has a name", () => {
  const grading = readFileSync(new URL("../../../server/src/codetrace_server/grading.py", import.meta.url), "utf-8");
  const skills = [...(/^SKILLS = \{([^}]+)\}/m.exec(grading)?.[1] ?? "").matchAll(/: "(\w+)"/g)].map((one) => one[1] ?? "");
  assert.ok(skills.length > 6 && skills.every((name) => SKILLS[name]), String(skills));
  const practice = readFileSync(new URL("../../../server/src/codetrace_server/api/practice.py", import.meta.url), "utf-8");
  const modes = [...(/^MODES = \{([\s\S]+?)^\}/m.exec(practice)?.[1] ?? "").matchAll(/^ {4}"(\w+)":/gm)].map((one) => one[1] ?? "");
  assert.deepEqual([...modes].sort(), Object.keys(MODES).sort());
});
