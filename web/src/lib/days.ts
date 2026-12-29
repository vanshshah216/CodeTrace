import { today as localDay } from "./text.ts";
import type { Progress } from "./types.ts";

type Day = Progress["days"][number];

/** The last days up to today, one after the other. Days without an answer are there too, otherwise a break would look like none. */
export function calendar(days: Day[], today = new Date(), length = 21): Day[] {
  const found = new Map(days.map((one) => [one.day, one]));
  return Array.from({ length }, (_, index) => {
    const date = new Date(today.getFullYear(), today.getMonth(), today.getDate() - (length - 1 - index), 12);
    const day = localDay(date);
    return found.get(day) ?? { day, answers: 0, right: 0 };
  });
}
