import assert from "node:assert/strict";
import { test } from "node:test";
import { languageOf, lines } from "../../src/lib/highlight.ts";
import { type Folder, tree } from "../../src/lib/tree.ts";
import type { FileHead } from "../../src/lib/types.ts";

const flat = (text: string, language: string) =>
  lines(text, language)
    .map((line) => line.map((token) => token.text).join(""))
    .join("\n");

test("colouring never changes the code", () => {
  const codes = [
    "",
    "\n\n",
    // biome-ignore lint/suspicious/noTemplateCurlyInString: this is the code of a user
    "const a = `one\ntwo ${b}\nthree`; // end",
    "def f():\n    '''doc\n    more'''\n    return 1\n",
    "<img src=x onerror=alert(1)>\n</script><script>alert(1)</script>",
    "/* never closed\nstill",
    "a\r\nb",
  ];
  for (const code of codes)
    for (const language of ["javascript", "typescript", "python", "java", "unknown"]) assert.equal(flat(code, language), code);
});

test("there is one entry for each line, and words get a kind", () => {
  const found = lines("const a = 1;\n// note\n", "javascript");
  assert.equal(found.length, 3);
  assert.deepEqual(found[0]?.[0], { text: "const", kind: "keyword" });
  assert.deepEqual(found[1], [{ text: "// note", kind: "comment" }]);
});

test("a very large file is shown without colours", () => {
  const found = lines("const a = 1;\n".repeat(30_000), "javascript");
  assert.equal(found.length, 30_001);
  assert.equal(found[0]?.[0]?.kind, "");
});

test("the language comes from the ending", () => {
  assert.deepEqual(["a.py", "A.java", "a.tsx", "a.jsx", "a"].map(languageOf), ["python", "java", "typescript", "javascript", "javascript"]);
});

test("files become folders, and lonely folders are joined", () => {
  const files = ["src/main/java/A.java", "src/main/java/b/B.java", "README.js"].map((path) => ({ path }) as FileHead);
  const root = tree(files);
  assert.deepEqual(
    root.files.map((file) => file.path),
    ["README.js"],
  );
  assert.equal(root.folders.length, 1);
  const [java] = root.folders as [Folder];
  assert.equal(java.name, "src/main/java");
  assert.equal(java.path, "src/main/java");
  assert.deepEqual(
    java.folders.map((folder) => folder.name),
    ["b"],
  );
});
