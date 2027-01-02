"use client";

import { useEffect, useRef, useState } from "react";
import { Prose } from "@/components/blocks";
import { Button, Notice } from "@/components/ui";
import { api, message } from "@/lib/api";
import { count } from "@/lib/text";
import type { FlashCard } from "@/lib/types";

/** One card after the other: think, turn, be honest. What wasn't known comes again at the end, until it is. */
export function Deck({ cards, project, turned }: { cards: FlashCard[]; project: string; turned?: () => unknown }) {
  const [queue, setQueue] = useState(cards);
  const [open, setOpen] = useState(false);
  const [round, setRound] = useState({ done: 0, known: 0, missed: [] as FlashCard[] });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const button = useRef<HTMLButtonElement>(null);
  const moved = useRef(false);
  const card = queue[round.done];

  // So that the whole deck works with the Enter key. Not at the beginning, because that would jump over the page.
  // biome-ignore lint/correctness/useExhaustiveDependencies: the button changes whenever the card does
  useEffect(() => {
    if (moved.current) button.current?.focus({ preventScroll: true });
  }, [open, round.done]);

  function begin(next: FlashCard[]) {
    moved.current = true;
    setQueue(next);
    setRound({ done: 0, known: 0, missed: [] });
    setOpen(false);
  }
  async function answer(known: boolean) {
    if (!card || busy) return;
    setBusy(true);
    setError("");
    try {
      await api("POST", `/projects/${project}/cards`, { key: card.key, known });
      moved.current = true;
      setRound({ done: round.done + 1, known: round.known + Number(known), missed: known ? round.missed : [...round.missed, card] });
      setOpen(false);
      turned?.();
    } catch (problem) {
      setError(message(problem));
    } finally {
      setBusy(false);
    }
  }

  if (!queue.length) return null;
  if (!card) {
    const { missed, known } = round;
    return (
      <div className="rounded-box border border-line bg-card p-6" aria-live="polite">
        <p className="font-display text-xl font-semibold">
          {missed.length ? `You knew ${known} of ${queue.length}` : `You knew ${queue.length === 1 ? "it" : `all ${queue.length}`}`}
        </p>
        <p className="mt-1.5 text-soft">
          {missed.length
            ? "That is normal. Go through the others again now, while the lesson is fresh."
            : "They come back after one day, then after 3, 7, 14 and 30 days. That is how they stay."}
        </p>
        <div className="mt-4 flex flex-wrap gap-3">
          {missed.length > 0 && (
            <Button ref={button} look="main" onClick={() => begin(missed)}>
              Repeat {count(missed.length, "card")}
            </Button>
          )}
          <Button ref={missed.length ? undefined : button} onClick={() => begin(cards)}>
            Go through all {cards.length} again
          </Button>
        </div>
      </div>
    );
  }
  return (
    <div>
      <div className="mb-2 flex items-center gap-4 text-sm text-soft">
        <span className="tabular-nums">
          Card {round.done + 1} of {queue.length}
        </span>
        <span className="flex h-1.5 flex-1 gap-0.5" aria-hidden="true">
          {queue.map((one, index) => (
            <span
              key={one.key}
              className={`flex-1 rounded-full ${index >= round.done ? "bg-line" : round.missed.includes(one) ? "bg-warn" : "bg-good"}`}
            />
          ))}
        </span>
      </div>
      <div className="flex min-h-64 flex-col rounded-box border border-line bg-card p-6 sm:p-8" aria-live="polite">
        {card.title && <p className="mb-2 text-sm text-soft">{card.title}</p>}
        <p className="font-display text-xl leading-snug font-semibold">
          <Prose text={card.front} />
        </p>
        {open ? (
          <div className="mt-5 border-t border-line pt-5 text-lg">
            <Prose text={card.back} />
          </div>
        ) : (
          <p className="mt-3 text-soft">Say the answer aloud before you turn the card.</p>
        )}
        <div className="mt-auto flex flex-wrap gap-3 pt-6">
          {open ? (
            <>
              <Button ref={button} look="main" disabled={busy} onClick={() => answer(true)}>
                I knew it
              </Button>
              <Button disabled={busy} onClick={() => answer(false)}>
                I didn't know it
              </Button>
            </>
          ) : (
            <Button
              ref={button}
              look="main"
              onClick={() => {
                moved.current = true;
                setOpen(true);
              }}
            >
              Show the answer
            </Button>
          )}
        </div>
      </div>
      {error && (
        <Notice tone="bad" className="mt-3">
          {error}
        </Notice>
      )}
    </div>
  );
}
