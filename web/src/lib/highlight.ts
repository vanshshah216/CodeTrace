import java from "highlight.js/lib/languages/java";
import javascript from "highlight.js/lib/languages/javascript";
import python from "highlight.js/lib/languages/python";
import typescript from "highlight.js/lib/languages/typescript";
import { createLowlight } from "lowlight";

export type Token = { text: string; kind: string };
type Node = { type: string; value?: string; properties?: { className?: string[] }; children?: Node[] };

const lowlight = createLowlight({ java, javascript, python, typescript });
const MOST = 300_000; // characters. Colouring more would block the page

/** Coloured tokens for each line. They become React elements, so nothing in a file can turn into HTML. */
export function lines(text: string, language: string): Token[][] {
  const known = lowlight.registered(language) && text.length < MOST;
  const found: Token[][] = [[]];
  const add = (value: string, kind: string) => {
    for (const [index, part] of value.split("\n").entries()) {
      if (index) found.push([]);
      if (part) found.at(-1)?.push({ text: part, kind });
    }
  };
  const walk = (node: Node, kind: string) => {
    if (node.type === "text") add(node.value ?? "", kind);
    for (const child of node.children ?? []) walk(child, child.properties?.className?.[0]?.replace("hljs-", "") ?? kind);
  };
  if (known) walk(lowlight.highlight(language, text) as Node, "");
  else add(text, "");
  return found;
}

export function languageOf(path: string): string {
  const ending = path.split(".").pop() ?? "";
  return { py: "python", java: "java", ts: "typescript", tsx: "typescript", mts: "typescript" }[ending] ?? "javascript";
}
