import { Brand } from "@/components/brand";
import { LinkButton } from "@/components/ui";

export default function NotFound() {
  return (
    <main id="main" className="mx-auto grid min-h-dvh max-w-xl content-center gap-4 px-5">
      <Brand />
      <h1 className="text-4xl">This page doesn't exist</h1>
      <p className="text-soft">The address may be wrong, or the project was deleted.</p>
      <div>
        <LinkButton href="/projects" look="main">
          Go to your projects
        </LinkButton>
      </div>
    </main>
  );
}
