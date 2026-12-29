import { Brand } from "@/components/brand";
import { LinkButton } from "@/components/ui";

/** The idea of the product in one picture: words, and the line that proves or disproves them. */
function Exchange() {
  const facts = [
    {
      ok: true,
      place: "orderRoutes.js:13",
      code: "router.route('/').post(protect, addOrderItems)",
      text: "Right. The check runs before the handler.",
    },
    {
      ok: false,
      place: "orderController.js:34",
      code: "const createdOrder = await order.save()",
      text: "Only the order is saved. Nothing lowers the stock.",
    },
  ];
  return (
    <figure className="rounded-box border border-line bg-card">
      <div className="border-b border-line p-5 sm:p-6">
        <p className="text-sm text-soft">Interviewer</p>
        <p className="font-medium">
          What happens when someone sends <code className="text-[0.9em]">POST /api/orders</code>?
        </p>
        <p className="mt-4 text-sm text-soft">You</p>
        <p>
          <span className="sweep [--when:0.5s]">First protect checks the token.</span> Then the order is saved{" "}
          <span className="sweep [--when:1.1s]">and the stock goes down.</span>
        </p>
      </div>
      <ul className="grid gap-px bg-line">
        {facts.map((fact) => (
          <li key={fact.place} className="bg-card p-5 sm:px-6">
            <p className={`font-medium ${fact.ok ? "text-good" : "text-bad"}`}>{fact.text}</p>
            <p className="mt-1.5 text-[0.8125rem]">
              <span className="mr-3 font-mono text-soft">{fact.place}</span>
              <code className="marked [overflow-wrap:anywhere]">{fact.code}</code>
            </p>
          </li>
        ))}
      </ul>
      <figcaption className="border-t border-line px-5 py-3 text-sm text-soft sm:px-6">
        Example with a practice shop that many students build
      </figcaption>
    </figure>
  );
}

function Drill() {
  const code = [
    ["12", "router.get('/:id', getProduct)", true],
    ["13", "router.get('/top', getTopProducts)", false],
  ] as const;
  return (
    <div className="rounded-box border border-line bg-card p-5">
      <p className="font-medium">
        These two routes were swapped. What does <code className="text-[0.9em]">GET /products/top</code> do now?
      </p>
      <pre className="my-4 overflow-x-auto rounded-lg bg-sunk p-3 text-[0.8125rem] leading-6">
        {code.map(([line, text, on]) => (
          <span key={line} className="block">
            <span className="mr-4 text-soft">{line}</span>
            <span className={on ? "marked" : ""}>{text}</span>
          </span>
        ))}
      </pre>
      <p className="text-soft">
        It looks for a product with the id <code className="text-[0.9em]">top</code>, because the first route that fits wins.
      </p>
    </div>
  );
}

const STEPS = [
  {
    title: "It reads your code",
    text: "Import a public GitHub link or a ZIP. In seconds you see how a click on the screen becomes a request, which checks run, and which data changes. Your code is read, never run.",
  },
  {
    title: "It asks about your code",
    text: "Not “What is React?”, but “Which screens stop working if this function is gone?”. Quizzes, drills with broken lines, design questions, and full mock interviews with follow-ups.",
  },
  {
    title: "It shows what you can defend",
    text: "Each answer is compared with proven facts. You see what is missing, with the exact line. A plan divides the days until your interview, and weak points come back.",
  },
];

const PROMISES = [
  ["Your code is never run", "It is only read, in a closed-off part of the server without internet."],
  ["Passwords and keys are removed", "This happens before anything is stored. The uploaded ZIP is deleted after reading."],
  ["AI only if you allow it", "Everything except automatic marking works without it. You decide for each project, with your own free key."],
  ["One click deletes everything", "Projects, answers and account are gone at once."],
] as const;

export default function Start() {
  return (
    <>
      <header className="mx-auto flex max-w-6xl items-center justify-between px-5 py-4">
        <Brand />
        <nav aria-label="Main" className="flex items-center gap-1 sm:gap-2">
          <LinkButton href="/accuracy" look="quiet" className="hidden sm:inline-flex">
            Accuracy
          </LinkButton>
          <LinkButton href="/login">Log in</LinkButton>
        </nav>
      </header>
      <main id="main">
        <section className="mx-auto grid max-w-6xl items-center gap-12 *:min-w-0 px-5 pt-10 pb-20 lg:grid-cols-[1fr_1.05fr] lg:pt-16">
          <div>
            <h1 className="text-[clamp(2.6rem,6vw,4.25rem)] leading-[1.02] font-bold tracking-[-0.03em]">
              Your project is on your resume. Can you defend it?
            </h1>
            <p className="mt-6 max-w-lg text-lg text-soft">
              CodeTrace reads your code, asks what an interviewer would ask, and checks each answer against the lines that prove it.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <LinkButton href="/signup" look="main" className="min-h-12 px-6 text-base">
                Import my project
              </LinkButton>
              <LinkButton href="/accuracy" className="min-h-12 px-6 text-base">
                How often is it right?
              </LinkButton>
            </div>
            <p className="mt-4 text-sm text-soft">Free. For JavaScript, TypeScript, Python and Java.</p>
          </div>
          <Exchange />
        </section>

        <section className="border-y border-line bg-card">
          <ol className="mx-auto grid max-w-6xl md:grid-cols-3 md:divide-x md:divide-line">
            {STEPS.map((step, index) => (
              <li
                key={step.title}
                className="border-b border-line px-5 py-10 last:border-0 md:border-b-0 md:px-8 md:first:pl-5 md:last:pr-5"
              >
                <p aria-hidden="true" className="mb-4 font-display text-3xl font-semibold text-soft">
                  {index + 1}
                </p>
                <h2 className="mb-2 text-xl">{step.title}</h2>
                <p className="text-soft">{step.text}</p>
              </li>
            ))}
          </ol>
        </section>

        <section className="mx-auto grid max-w-6xl items-center gap-10 *:min-w-0 px-5 py-20 lg:grid-cols-2 lg:gap-16">
          <div>
            <h2 className="text-3xl sm:text-4xl">The code knows the answer, not the AI</h2>
            <p className="mt-4 text-lg text-soft">
              An AI that reads your project and quizzes you can be wrong, and you would learn the mistake by heart. CodeTrace works the
              other way round: a program finds the facts in your code, and each one points at a line that you can open.
            </p>
            <p className="mt-4 text-lg text-soft">
              An AI only compares your words with these facts, and has to quote you. If the quote isn't in your answer, its verdict doesn't
              count.
            </p>
          </div>
          <Drill />
        </section>

        <section className="border-t border-line">
          <div className="mx-auto max-w-6xl px-5 py-20">
            <h2 className="max-w-xl text-3xl sm:text-4xl">Your code stays yours</h2>
            <dl className="mt-8 grid gap-x-12 gap-y-7 sm:grid-cols-2">
              {PROMISES.map(([title, text]) => (
                <div key={title}>
                  <dt className="font-medium">{title}</dt>
                  <dd className="mt-1 text-soft">{text}</dd>
                </div>
              ))}
            </dl>
          </div>
        </section>

        <section className="border-t border-line bg-card">
          <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-6 px-5 py-14">
            <h2 className="max-w-xl text-3xl">Find the question you can't answer before they ask it</h2>
            <LinkButton href="/signup" look="main" className="min-h-12 px-6 text-base">
              Import my project
            </LinkButton>
          </div>
        </section>
      </main>
      <footer className="mx-auto flex max-w-6xl flex-wrap justify-between gap-4 px-5 py-8 text-sm text-soft">
        <p>CodeTrace prepares you before an interview. It gives no help during one.</p>
      </footer>
    </>
  );
}
