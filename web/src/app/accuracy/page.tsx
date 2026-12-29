import type { Metadata } from "next";
import { Brand } from "@/components/brand";
import { LinkButton } from "@/components/ui";

export const metadata: Metadata = { title: "How accurate is CodeTrace?" };

type Row = { what: string; result: string; how: string };

const CODE: Row[] = [
  {
    what: "Connections between functions that are correct",
    result: "1,814 of 1,819",
    how: "Compared with the TypeScript compiler, the Java compiler and Jedi for Python, on six public projects that CodeTrace had never seen",
  },
  {
    what: "Connections that it finds",
    result: "1,785 of 1,823",
    how: "Same test. The other tools can't find everything either, so the real share is lower, about 90% in the worst case",
  },
  {
    what: "Routes that it finds",
    result: "145 of 145",
    how: "Eight projects with a published list of their routes. Measured after repairs, so this is not a blind test",
  },
  {
    what: "Quiz solutions that are correct",
    result: "210 of 210",
    how: "Checked by hand on six new projects. An earlier round found 1 wrong solution in 95. Its cause was repaired",
  },
];

const GRADING: Row[] = [
  {
    what: "Groq's AI, answers about code: “you said this” was wrong",
    result: "0 of 23",
    how: "On our own test answers, which were never used while building. Without CodeTrace's own check it would have been 3 of 29. But 23 are too few to prove the goal, and an AI, Claude, wrote both the answers and the right verdicts",
  },
  {
    what: "Groq's AI, answers about school science: the same mistake",
    result: "6 of 16",
    how: "Real students, marked by people for a research contest. This misses the goal by far. It is not about code, so CodeTrace can't check here whether the words fit the fact, but it shows that the AI alone is too generous",
  },
  {
    what: "Groq's AI, answers about code: all verdicts that are right",
    result: "43 of 54",
    how: "Only comparing words reaches 32. The most common weakness: it noticed only 3 of 7 contradictions. The others became “missing” or “can't tell”",
  },
  {
    what: "Without any AI, only comparing words: “you said this” was wrong",
    result: "12 of 33",
    how: "This is why CodeTrace doesn't mark by keywords, and lets you compare yourself if you use no AI",
  },
  {
    what: "A small AI on the own computer (llama3.2:3b): all verdicts that are right",
    result: "11 of 54",
    how: "Too weak to recommend. It rarely dares to give a verdict",
  },
  {
    what: "Answers about nine real projects, marked by a person",
    result: "Not measured yet",
    how: "45 answers are ready to be marked. This will be the most important test, because it is about code and nobody could tune with it",
  },
];

function Results({ title, intro, rows }: { title: string; intro: string; rows: Row[] }) {
  return (
    <section className="mt-12">
      <h2 className="text-2xl">{title}</h2>
      <p className="mt-2 max-w-2xl text-soft">{intro}</p>
      <dl className="mt-5 divide-y divide-line border-y border-line">
        {rows.map((row) => (
          <div key={row.what} className="grid gap-x-8 gap-y-1 py-5 sm:grid-cols-[1fr_11rem]">
            <dt className="font-medium">{row.what}</dt>
            <dd className="font-display text-xl font-semibold sm:text-right">{row.result}</dd>
            <dd className="max-w-xl text-soft">{row.how}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}

export default function Accuracy() {
  return (
    <>
      <header className="mx-auto flex max-w-3xl items-center justify-between px-5 py-4">
        <Brand />
        <LinkButton href="/login">Log in</LinkButton>
      </header>
      <main id="main" className="mx-auto max-w-3xl px-5 pt-10 pb-24">
        <h1 className="text-4xl sm:text-5xl">How often is it right?</h1>
        <p className="mt-5 max-w-2xl text-lg text-soft">
          A tool that teaches you something wrong about your own code is worse than none. So these are measured numbers, with the weak ones
          included. Last measured in December 2026.
        </p>
        <Results
          title="Reading the code"
          intro="No AI is involved here. What can't be proven is left out, and shown as a gap."
          rows={CODE}
        />
        <Results
          title="Marking written answers"
          intro="The worst mistake is praise for something wrong, because you would repeat it in the interview. The goal: when CodeTrace says “you said this”, it is wrong at most 5 times in 100. That is not proven yet, so check a verdict before you rely on it."
          rows={GRADING}
        />
        <section className="mt-12 max-w-2xl">
          <h2 className="text-2xl">What this doesn't show</h2>
          <ul className="mt-4 list-disc space-y-2 pl-5 text-soft">
            <li>The test projects are mostly well known and tidy. Yours may be messier, and then more is missing.</li>
            <li>Python without types is the weakest language. Calls such as “user.save()” often stay open.</li>
            <li>
              Reasons, such as why you chose a database, are not in the code. Feedback on them is about good reasoning, not about truth.
            </li>
            <li>Nobody has measured yet whether people do better in real interviews after using CodeTrace.</li>
          </ul>
          <p className="mt-6">Something wrong with a question? Use “I disagree” below the answer. It stops counting at once.</p>
        </section>
      </main>
    </>
  );
}
