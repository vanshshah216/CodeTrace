"use client";

import { useMemo, useState } from "react";
import { Deck } from "@/components/cards";
import { useProject } from "@/components/project";
import { Button, Card, LinkButton, PageTitle, Waiting } from "@/components/ui";
import { useApi } from "@/lib/api";
import { count } from "@/lib/text";
import type { Course, FlashCard } from "@/lib/types";

const MOST = 20; // in one sitting

type Choice = { name: string; cards: FlashCard[] };

export default function CardsPage() {
  const { id } = useProject();
  const { data: cards, error, mutate } = useApi<FlashCard[]>(`/projects/${id}/cards`, { revalidateOnFocus: false });
  const { data: course } = useApi<Course>(`/projects/${id}/course`);
  const [choice, setChoice] = useState<Choice | null>(null);
  const chapters = useMemo(
    () =>
      (course?.chapters ?? [])
        .map((chapter) => ({ ...chapter, cards: (cards ?? []).filter((card) => card.chapter === chapter.id) }))
        .filter((chapter) => chapter.cards.length),
    [cards, course],
  );
  if (!cards) return <Waiting error={error} retry={() => mutate()} />;
  const of = (state: FlashCard["state"], from = cards) => from.filter((card) => card.state === state);
  const again = of("again");
  const fresh = of("new").filter((card) => card.chapter !== "library");
  const read = new Set(
    course?.chapters.flatMap((chapter) => chapter.lessons.filter((lesson) => lesson.state !== "new").map((lesson) => lesson.id)),
  );
  // New cards from lessons that were read come before the ones from lessons that weren't.
  const order = (some: FlashCard[]) => [...some].sort((a, b) => Number(read.has(b.lesson)) - Number(read.has(a.lesson)));
  const begin = (name: string, some: FlashCard[]) => {
    setChoice({ name, cards: some.slice(0, MOST) });
    window.scrollTo({ top: 0 });
  };

  if (choice)
    return (
      <div className="mx-auto max-w-2xl">
        <PageTitle
          title={choice.name}
          action={
            <Button
              onClick={() => {
                setChoice(null);
                mutate();
              }}
            >
              All collections
            </Button>
          }
        />
        <Deck cards={choice.cards} project={id} />
      </div>
    );
  return (
    <>
      <PageTitle title="Flashcards">
        {count(cards.length, "card")} from the lessons of this project. A card that you knew comes back after 1, 3, 7, 14 and 30 days. One
        that you didn't know comes back at once.
      </PageTitle>
      <Card className="mb-10 border-ink">
        <h2 className="text-xl">{again.length ? `${count(again.length, "card")} to repeat` : "Nothing to repeat right now"}</h2>
        <p className="mt-1.5 mb-4 text-soft">
          {again.length
            ? "Difficult ones and those whose time has come. Up to 20 at once are enough."
            : of("known").length
              ? "Everything that you turned so far is still fresh. New cards bring you further."
              : "You haven't turned a card yet. Read a lesson first, then its cards make sense."}
        </p>
        <div className="flex flex-wrap gap-3">
          {again.length > 0 && (
            <Button look="main" onClick={() => begin("Cards to repeat", again)}>
              Repeat {Math.min(MOST, again.length)}
            </Button>
          )}
          {!again.length && !of("known").length && (
            <LinkButton look="main" href={`/projects/${id}/learn`}>
              Go to the course
            </LinkButton>
          )}
          {fresh.length > 0 && <Button onClick={() => begin("New cards", order(fresh))}>{Math.min(MOST, fresh.length)} new cards</Button>}
        </div>
      </Card>
      <h2 className="mb-2 text-xl">By topic</h2>
      <ul className="border-t border-line">
        {chapters.map((chapter) => {
          const known = of("known", chapter.cards).length;
          const due = of("again", chapter.cards);
          // First what is difficult, then what is new, then the rest.
          const sorted = [...due, ...order(of("new", chapter.cards)), ...of("known", chapter.cards)];
          return (
            <li key={chapter.id} className="flex flex-wrap items-center gap-x-6 gap-y-1 border-b border-line py-3">
              <div className="min-w-0 flex-1 basis-60">
                <h3 className="text-lg">{chapter.title}</h3>
                <p className="text-sm text-soft">
                  {known} of {chapter.cards.length} known{due.length > 0 && `, ${due.length} to repeat`}
                </p>
              </div>
              <div aria-hidden="true" className="hidden h-2 w-40 overflow-hidden rounded-full bg-sunk sm:block">
                <div className="h-full bg-good" style={{ width: `${(known / chapter.cards.length) * 100}%` }} />
              </div>
              <Button aria-label={`Practise ${chapter.title}`} onClick={() => begin(chapter.title, sorted)}>
                Practise
              </Button>
            </li>
          );
        })}
      </ul>
    </>
  );
}
