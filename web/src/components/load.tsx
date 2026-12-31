"use client";

import { useId, useState } from "react";
import { inputLook } from "@/components/ui";
import { advice, calculate, PEAK, rough, space } from "@/lib/learn";

const PEOPLE = [1000, 10_000, 100_000, 1_000_000, 100_000_000];
const SIZES = [
  [200, "a short text"],
  [2000, "a form"],
  [300_000, "a picture"],
  [20_000_000, "a video"],
] as const;

/** The first five minutes of a system design interview, with numbers that one can change. */
export function LoadCalculator({ trips = 2 }: { trips?: number }) {
  const [people, setPeople] = useState(100_000);
  const [requests, setRequests] = useState(20);
  const [reads, setReads] = useState(trips);
  const [bytes, setBytes] = useState(2000);
  const form = useId();
  const { day, second, peak, database, year } = calculate({ people, requests, reads, entries: 1, bytes });
  const number = (text: string) => Math.min(1000, Math.max(1, Math.round(Number(text)) || 1));
  const lines = [
    [`${rough(people)} people × ${requests} requests`, `${rough(day)} requests a day`],
    ["÷ 100,000 seconds, which is about one day", `${rough(second)} per second`],
    [`× ${PEAK} at the busiest time of the day`, `${rough(peak)} per second`],
    [`× ${reads} trips to the database for each`, `${rough(database)} database trips per second`],
    [`1 new entry each, ${space(bytes)}, for 365 days`, `${space(year)} more data each year`],
  ];
  return (
    <div className="grid gap-6 rounded-box border border-line bg-card p-5 sm:p-6 lg:grid-cols-[minmax(0,17rem)_minmax(0,1fr)] lg:gap-10">
      <div className="grid content-start gap-4">
        <div>
          <label htmlFor={`${form}p`} className="mb-1 block font-medium">
            People a day
          </label>
          <select id={`${form}p`} value={people} onChange={(event) => setPeople(Number(event.target.value))} className={inputLook}>
            {PEOPLE.map((one) => (
              <option key={one} value={one}>
                {rough(one)}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor={`${form}r`} className="mb-1 block font-medium">
            Requests from each person
          </label>
          <input
            id={`${form}r`}
            type="number"
            min={1}
            max={1000}
            value={requests}
            onChange={(event) => setRequests(number(event.target.value))}
            className={inputLook}
          />
        </div>
        <div>
          <label htmlFor={`${form}d`} className="mb-1 block font-medium">
            Database trips for each request
          </label>
          <input
            id={`${form}d`}
            type="number"
            min={1}
            max={1000}
            value={reads}
            onChange={(event) => setReads(number(event.target.value))}
            className={inputLook}
          />
        </div>
        <div>
          <label htmlFor={`${form}s`} className="mb-1 block font-medium">
            What each person adds
          </label>
          <select id={`${form}s`} value={bytes} onChange={(event) => setBytes(Number(event.target.value))} className={inputLook}>
            {SIZES.map(([size, name]) => (
              <option key={size} value={size}>
                {name}, {space(size)}
              </option>
            ))}
          </select>
        </div>
      </div>
      <div aria-live="polite">
        <dl>
          {lines.map(([how, result]) => (
            <div key={how} className="flex flex-wrap items-baseline justify-between gap-x-6 border-b border-line py-2.5">
              <dt className="text-soft">{how}</dt>
              <dd className="ml-auto text-right font-medium">{result}</dd>
            </div>
          ))}
        </dl>
        <p className="mt-4">{advice(peak)}</p>
        <p className="mt-2 text-sm text-soft">
          These are guesses for thinking aloud. What your project really manages, only a measurement can tell.
        </p>
      </div>
    </div>
  );
}
