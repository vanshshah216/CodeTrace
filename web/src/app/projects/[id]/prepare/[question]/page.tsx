"use client";

import { ArrowLeft, ArrowRight, Check, X } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { type ReactNode, useState } from "react";
import { Proof, Prose, Spoken } from "@/components/blocks";
import { useProject } from "@/components/project";
import { Button, LinkButton, Notice, PageTitle, Waiting } from "@/components/ui";
import { api, message, useApi } from "@/lib/api";
import { LEVELS, spoken } from "@/lib/text";
import type { Prepared } from "@/lib/types";

function Part({ title, hint, children }: { title: string; hint?: ReactNode; children: ReactNode }) {
  return (
    <section>
      <h2 className="text-[1.375rem]">{title}</h2>
      {hint && <p className="mt-1 text-[0.9375rem] text-soft">{hint}</p>}
      <div className="mt-3 grid grid-cols-1 gap-3">{children}</div>
    </section>
  );
}

const Texts = ({ texts }: { texts: string[] }) =>
  texts.map((text) => (
    <p key={text}>
      <Prose text={text} />
    </p>
  ));

function QuestionRoom({ name }: { name: string }) {
  const { id } = useProject();
  const address = `/projects/${id}/prepare/${encodeURIComponent(name)}`;
  const { data: question, error, mutate } = useApi<Prepared>(address, { revalidateOnFocus: false });
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState("");
  if (error?.status === 404)
    return (
      <PageTitle title="This question doesn't exist">
        <div className="mt-5">
          <LinkButton href={`/projects/${id}/prepare`}>See all questions</LinkButton>
        </div>
      </PageTitle>
    );
  if (!question) return <Waiting error={error} retry={() => mutate()} />;
  async function mark() {
    setBusy(true);
    setProblem("");
    try {
      const { ready } = await api<{ ready: boolean }>("PUT", address, { done: !question?.ready });
      await mutate((old) => old && { ...old, ready }, { revalidate: false });
    } catch (fault) {
      setProblem(message(fault));
    } finally {
      setBusy(false);
    }
  }
  const { before, after, gaps, seconds } = question;
  return (
    <article className="max-w-[46rem]">
      <p className="mb-2 text-sm text-soft">
        <Link href={`/projects/${id}/prepare`} className="text-link underline underline-offset-3">
          Interview preparation
        </Link>
        , {LEVELS[question.level]?.toLowerCase()}
      </p>
      <PageTitle title={question.prompt.replaceAll("`", "")} />
      <div className="grid grid-cols-1 gap-11 text-[1.0625rem] leading-[1.7]">
        <Part title="What they really want to know">
          <Texts texts={question.asks} />
        </Part>
        {question.concepts.length > 0 && (
          <Part title="What you need to understand first" hint="One sentence each. The link opens the whole lesson.">
            <ul>
              {question.concepts.map((concept) => (
                <li key={concept.id} className="border-b border-line py-2 first:pt-0 last:border-0">
                  <Link href={`/projects/${id}/learn/${concept.id}`} className="font-medium text-link underline-offset-3 hover:underline">
                    <Prose text={concept.title} />
                  </Link>
                  <span className="block text-soft">
                    <Prose text={concept.text} />
                  </span>
                </li>
              ))}
            </ul>
          </Part>
        )}
        <Part title="How to think about it">
          <Texts texts={question.explain} />
          {question.facts.length > 0 && (
            <ul className="grid grid-cols-1 gap-2 border-t border-line pt-3">
              {question.facts.map((fact) => (
                <li key={fact.text}>
                  <Prose text={fact.text} />
                  <Proof places={fact.evidence} project={id} />
                </li>
              ))}
            </ul>
          )}
        </Part>
        <Part
          title="An answer that you can say"
          hint={
            gaps
              ? `Made from your code and your texts, about ${spoken(seconds)} aloud. ${gaps === 1 ? "One part is" : `${gaps} parts are`} missing, because only you know ${gaps === 1 ? "it" : "them"}.`
              : `Made from your code and your texts, about ${spoken(seconds)} aloud. Change the words until they sound like you.`
          }
        >
          <Spoken answer={question.answer} project={id} refresh={() => mutate()} />
        </Part>
        {question.follow.length > 0 && (
          <Part title="What they could ask next" hint="Answer aloud first, then open it.">
            <ul className="border-t border-line">
              {question.follow.map((one) => (
                <li key={one.question} className="border-b border-line">
                  <details>
                    <summary className="py-3 font-medium">
                      <Prose text={one.question} />
                    </summary>
                    <p className="pb-4 pl-4">
                      <Prose text={one.answer} />
                    </p>
                  </details>
                </li>
              ))}
            </ul>
          </Part>
        )}
        {question.mistakes.length > 0 && (
          <Part title="What goes wrong here">
            <ul className="grid grid-cols-1 gap-2">
              {question.mistakes.map((mistake) => (
                <li key={mistake} className="grid grid-cols-[1.25rem_minmax(0,1fr)] gap-x-2.5">
                  <X className="mt-1.5 size-4 text-bad" aria-hidden />
                  <span>
                    <Prose text={mistake} />
                  </span>
                </li>
              ))}
            </ul>
          </Part>
        )}
      </div>
      {problem && (
        <Notice tone="bad" className="mt-8">
          {problem}
        </Notice>
      )}
      <div className="mt-10 flex flex-wrap items-center gap-3 border-t border-line pt-6">
        <Button look={question.ready ? "plain" : "main"} busy={busy} aria-pressed={!!question.ready} onClick={mark}>
          {question.ready && <Check className="size-4 text-good" aria-hidden />}
          {question.ready ? "I can answer this" : "I can answer this from memory"}
        </Button>
        {before && (
          <LinkButton look="quiet" href={`/projects/${id}/prepare/${before.id}`} title={before.prompt.replaceAll("`", "")}>
            <ArrowLeft className="size-4" aria-hidden /> Question before
          </LinkButton>
        )}
        {after && (
          <LinkButton
            look={question.ready ? "main" : "quiet"}
            href={`/projects/${id}/prepare/${after.id}`}
            title={after.prompt.replaceAll("`", "")}
          >
            Next question <ArrowRight className="size-4" aria-hidden />
          </LinkButton>
        )}
      </div>
    </article>
  );
}

export default function PreparedQuestion() {
  const { question } = useParams<{ question: string }>();
  return <QuestionRoom key={question} name={question} />;
}
