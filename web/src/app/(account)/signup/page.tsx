import type { Metadata } from "next";
import { Suspense } from "react";
import { AccountForm } from "@/components/account-forms";

export const metadata: Metadata = { title: "Create your account" };

export default function Signup() {
  return (
    <Suspense>
      <AccountForm kind="signup" />
    </Suspense>
  );
}
