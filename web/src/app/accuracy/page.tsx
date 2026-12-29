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
    what: "Small local AI: “you said this” was wrong",
    result: "1 of 9",
    how: "On our own test answers. It rarely dares to give a verdict: only 31 of 128 were right. Too weak to recommend",
  },
  {
    what: "Without any AI, only comparing words",
    result: "29 of 80 wrong",
    how: "This is why CodeTrace doesn't mark by keywords, and lets you compare yourself if you use no AI",
  },
  {
    what: "Groq, gpt-oss-120b",
    result: "Not measured yet",
    how: "The test is ready: our own answers, 45 answers marked by a person, and a public set of student answers",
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
          intro="The worst mistake is praise for something wrong, because you would repeat it in the interview. The goal: when CodeTrace says “you said this”, it is wrong at most 5 times in 100."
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
