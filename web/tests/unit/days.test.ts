import assert from "node:assert/strict";
import { test } from "node:test";
import { calendar } from "../../src/lib/days.ts";

test("days without an answer are shown too", () => {
  const today = new Date(2027, 0, 2, 0, 30);
  const days = [
    { day: "2026-12-30", answers: 4, right: 3 },
    { day: "2027-01-02", answers: 1, right: 0 },
    { day: "2026-01-01", answers: 9, right: 9 }, // too long ago
  ];
  const shown = calendar(days, today, 5);
  assert.deepEqual(
    shown.map((one) => [one.day, one.answers]),
    [
      ["2026-12-29", 0],
      ["2026-12-30", 4],
      ["2026-12-31", 0],
      ["2027-01-01", 0],
      ["2027-01-02", 1],
    ],
  );
  assert.equal(calendar([], today).length, 21);
});

test("no day is lost or doubled when the clocks change", () => {
  const shown = calendar([], new Date(2027, 3, 5, 23, 30), 21).map((one) => one.day);
  assert.equal(new Set(shown).size, 21);
  assert.equal(shown[20], "2027-04-05");
});
