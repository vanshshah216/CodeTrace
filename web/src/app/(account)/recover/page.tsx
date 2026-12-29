import type { Metadata } from "next";
import { Suspense } from "react";
import { AccountForm } from "@/components/account-forms";

export const metadata: Metadata = { title: "Set a new password" };

export default function Recover() {
  return (
    <Suspense>
      <AccountForm kind="recover" />
    </Suspense>
  );
}
