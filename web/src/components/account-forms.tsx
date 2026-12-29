"use client";

import { Check, Copy } from "lucide-react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { type FormEvent, useState } from "react";
import { useSWRConfig } from "swr";
import { Button, Field, inputLook, Notice } from "@/components/ui";
import { api, message } from "@/lib/api";

/** Only addresses inside this website. */
export function inside(next: string | null): string {
  return next && /^\/[A-Za-z0-9]/.test(next) ? next : "/projects";
}

function useSend() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function send<T>(work: () => Promise<T>): Promise<T | null> {
    setBusy(true);
    setError("");
    try {
      return await work();
    } catch (problem) {
      setError(message(problem));
      return null;
    } finally {
      setBusy(false);
    }
  }
  return { busy, error, send };
}

const values = (event: FormEvent<HTMLFormElement>) => {
  event.preventDefault();
  return Object.fromEntries(new FormData(event.currentTarget)) as Record<string, string>;
};

function Name() {
  return (
    <Field label="Username" hint="3 to 30 letters, digits, - or _">
      {(id, hint) => (
        <input
          id={id}
          aria-describedby={hint}
          name="name"
          required
          minLength={3}
          maxLength={30}
          pattern="[A-Za-z0-9_\-]+"
          autoComplete="username"
          autoCapitalize="none"
          spellCheck={false}
          className={inputLook}
        />
      )}
    </Field>
  );
}

function Password({ fresh, label = "Password", name = "password" }: { fresh?: boolean; label?: string; name?: string }) {
  const [shown, setShown] = useState(false);
  return (
    <Field label={label} hint={fresh ? "At least 12 characters. Several words are easy to remember." : undefined}>
      {(id, hint) => (
        <div className="relative">
          <input
            id={id}
            aria-describedby={hint}
            name={name}
            type={shown ? "text" : "password"}
            required
            minLength={fresh ? 12 : 1}
            maxLength={200}
            autoComplete={fresh ? "new-password" : "current-password"}
            className={`${inputLook} pr-16`}
          />
          <button
            type="button"
            onClick={() => setShown(!shown)}
            aria-pressed={shown}
            className="absolute inset-y-0 right-0 px-3 text-sm text-soft hover:text-ink"
          >
            {shown ? "Hide" : "Show"}
            <span className="sr-only"> password</span>
          </button>
        </div>
      )}
    </Field>
  );
}

export function RecoveryCode({ code, next }: { code: string; next: string }) {
  const [copied, setCopied] = useState(false);
  const [saved, setSaved] = useState(false);
  const router = useRouter();
  return (
    <div className="grid gap-5">
      <h1 className="text-3xl">Keep this recovery code</h1>
      <p className="text-soft">
        CodeTrace doesn't ask for an email address, so nobody can send you a new password. If you forget it, this code is the only way back
        into your account. It is shown once.
      </p>
      <div className="flex items-center gap-2 rounded-box border border-line bg-card p-4">
        <code className="marked min-w-0 flex-1 text-lg font-semibold [overflow-wrap:anywhere]">{code}</code>
        <Button
          onClick={async () => {
            await navigator.clipboard.writeText(code);
            setCopied(true);
          }}
        >
          {copied ? <Check className="size-4" aria-hidden /> : <Copy className="size-4" aria-hidden />}
          {copied ? "Copied" : "Copy"}
        </Button>
      </div>
      <label className="flex items-start gap-3">
        <input type="checkbox" checked={saved} onChange={(event) => setSaved(event.target.checked)} className="mt-1 size-4.5 accent-link" />
        I wrote it down or saved it in my password manager
      </label>
      <Button look="main" disabled={!saved} onClick={() => router.replace(next)}>
        Continue
      </Button>
    </div>
  );
}

export function AccountForm({ kind }: { kind: "login" | "signup" | "recover" }) {
  const { busy, error, send } = useSend();
  const [code, setCode] = useState("");
  const router = useRouter();
  const { mutate } = useSWRConfig();
  const asked = useSearchParams().get("next");
  const next = inside(asked);
  const keep = asked ? `?next=${encodeURIComponent(next)}` : "";
  if (code) return <RecoveryCode code={code} next={next} />;

  async function submit(event: FormEvent<HTMLFormElement>) {
    const body = values(event);
    const done = await send(() => api<{ recovery_code?: string }>("POST", `/auth/${kind}`, body));
    if (!done) return;
    await mutate(() => true, undefined, { revalidate: false });
    if (done.recovery_code) setCode(done.recovery_code);
    else router.replace(next);
  }

  const text = {
    login: { title: "Log in", button: "Log in" },
    signup: { title: "Create your account", button: "Create account" },
    recover: { title: "Set a new password", button: "Set password" },
  }[kind];
  return (
    <form onSubmit={submit} className="grid gap-5">
      <h1 className="text-3xl">{text.title}</h1>
      {kind === "signup" && <p className="text-soft">A name and a password. No email address, no card.</p>}
      {kind === "recover" && (
        <p className="text-soft">You got a recovery code when you created your account. You will get a new one now.</p>
      )}
      <Name />
      {kind === "recover" && (
        <Field label="Recovery code">
          {(id) => (
            <input
              id={id}
              name="code"
              required
              placeholder="XXXXX-XXXXX-XXXXX-XXXXX"
              autoComplete="off"
              spellCheck={false}
              className={`${inputLook} font-mono`}
            />
          )}
        </Field>
      )}
      <Password fresh={kind !== "login"} label={kind === "recover" ? "New password" : "Password"} />
      {error && <Notice tone="bad">{error}</Notice>}
      <Button look="main" type="submit" busy={busy} className="min-h-11">
        {text.button}
      </Button>
      <p className="flex flex-wrap gap-x-5 gap-y-2 text-sm text-soft">
        {kind !== "login" && (
          <Link className="text-link underline underline-offset-3" href={`/login${keep}`}>
            Log in instead
          </Link>
        )}
        {kind !== "signup" && (
          <Link className="text-link underline underline-offset-3" href={`/signup${keep}`}>
            Create an account
          </Link>
        )}
        {kind === "login" && (
          <Link className="text-link underline underline-offset-3" href="/recover">
            Forgot your password?
          </Link>
        )}
      </p>
    </form>
  );
}

export function ChangePassword() {
  const { busy, error, send } = useSend();
  const [done, setDone] = useState(false);
  return (
    <form
      className="grid max-w-sm gap-4"
      onSubmit={async (event) => {
        const form = event.currentTarget;
        const body = values(event);
        setDone(false);
        if (await send(() => api("POST", "/auth/password", body))) {
          setDone(true);
          form.reset();
        }
      }}
    >
      <Password name="old" label="Current password" />
      <Password name="new" label="New password" fresh />
      {error && <Notice tone="bad">{error}</Notice>}
      {done && <Notice tone="good">Your password is changed. All other devices are logged out.</Notice>}
      <Button type="submit" busy={busy} className="justify-self-start">
        Change password
      </Button>
    </form>
  );
}

export function DeleteAccount() {
  const { busy, error, send } = useSend();
  const router = useRouter();
  const { mutate } = useSWRConfig();
  return (
    <form
      className="grid gap-4"
      onSubmit={async (event) => {
        const body = values(event);
        const gone = await send(async () => {
          await api("DELETE", "/auth/me", body);
          return true;
        });
        if (gone) {
          await mutate(() => true, undefined, { revalidate: false });
          router.replace("/");
        }
      }}
    >
      <p>Your account, all projects, answers and your AI key are deleted at once. Nobody can bring them back.</p>
      <Password label="Your password" />
      {error && <Notice tone="bad">{error}</Notice>}
      <Button look="danger" type="submit" busy={busy}>
        Delete my account forever
      </Button>
    </form>
  );
}
