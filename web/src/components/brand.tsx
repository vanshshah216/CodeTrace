import Link from "next/link";

/** Three lines of code, one of them marked. */
export function Brand({ href = "/" }: { href?: string }) {
  return (
    <Link href={href} className="inline-flex min-h-10 items-center gap-2.5 font-display text-lg font-semibold tracking-tight">
      <svg viewBox="0 0 24 24" className="size-6" aria-hidden="true">
        <path d="M3 6h9M3 18h12" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" opacity=".45" />
        <path d="M3 12h18" stroke="var(--marker)" strokeWidth="6" />
        <path d="M4 12h13" stroke="#14181f" strokeWidth="2.5" strokeLinecap="round" />
      </svg>
      CodeTrace
    </Link>
  );
}
