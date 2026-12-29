import type { Metadata } from "next";
import { Suspense } from "react";
import { AccountForm } from "@/components/account-forms";

export const metadata: Metadata = { title: "Log in" };

export default function Login() {
  return (
    <Suspense>
      <AccountForm kind="login" />
    </Suspense>
  );
}
