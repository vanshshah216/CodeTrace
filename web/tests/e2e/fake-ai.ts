/**
 * Takes the place of the AI in the end-to-end test: node tests/e2e/fake-ai.ts [port]
 *
 * It answers in the form that the server asks for, and always the same way, so that the test can expect results. It says nothing
 * about how well a real AI marks: that is measured in analyzer/eval.
 */
import { createServer } from "node:http";

const port = Number(process.argv[2] ?? 11999);
const names = (text: string) => text.match(/`[^`]+`/g)?.map((name) => name.slice(1, -1).toLowerCase()) ?? [];

function mark(material: string) {
  const [question = "", answer = ""] = material.split("The student's answer, the only text to quote from:\n");
  const sentences = answer.split(/(?<=[.!?])\s+/).map((sentence) => sentence.trim());
  const facts = [...question.matchAll(/^(\d+)\. (.*)$/gm)].map(([, number, fact = ""], index) => {
    const wanted = names(fact);
    const found = wanted.length
      ? sentences.find((sentence) => wanted.every((name) => sentence.toLowerCase().includes(name)))
      : sentences[index];
    return { number: Number(number), quote: found ?? "", verdict: found ? "stated" : "missing" };
  });
  return { facts };
}

function explain(material: string) {
  const lines = [...material.matchAll(/^([A-Z]\d+)\s\s(.*\S.*)$/gm)];
  const calls = lines.filter(([, , text = ""]) => /\w+\(/.test(text)).slice(0, 2);
  return { sentences: calls.map(([, ref, text = ""]) => ({ text: `This line calls \`${text.match(/(\w+)\(/)?.[1]}\`.`, lines: [ref] })) };
}

createServer((request, response) => {
  let body = "";
  request.on("data", (part) => {
    body += part;
  });
  request.on("end", () => {
    const { messages } = JSON.parse(body) as { messages: { content: string }[] };
    const material = messages.map((message) => message.content).join("\n");
    const data = material.includes("The student's answer") ? mark(material) : explain(material);
    response.writeHead(200, { "content-type": "application/json" });
    response.end(JSON.stringify({ choices: [{ message: { content: JSON.stringify(data) } }] }));
  });
}).listen(port, process.env.HOST ?? "127.0.0.1", () => console.log(`The stand-in AI listens on ${port}`));
