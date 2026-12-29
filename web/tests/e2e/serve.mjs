/** Starts the built website like the container does: npm run build && node tests/e2e/serve.mjs */
import { cpSync } from "node:fs";

cpSync(".next/static", ".next/standalone/.next/static", { recursive: true });
process.env.PORT ??= "4180";
process.env.HOSTNAME ??= "127.0.0.1";
await import("../../.next/standalone/server.js");
