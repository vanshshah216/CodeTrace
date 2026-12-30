// Ask the TypeScript compiler, an independent tool, where every call in a JS/TS project leads.
// Usage: node oracle_typescript.mjs <root> <our result.json> <out.json> <folder holding node_modules>
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";

const [root, ours, out, modules] = process.argv.slice(2);
const ts = createRequire(path.join(path.resolve(modules), "x.js"))("typescript");
const base = path.resolve(root).replaceAll("\\", "/");
const files = JSON.parse(fs.readFileSync(ours, "utf8")).files
  .filter((f) => ["javascript", "typescript"].includes(f.language)).map((f) => `${base}/${f.path}`);

const options = { allowJs: true, noEmit: true, skipLibCheck: true, jsx: ts.JsxEmit.Preserve, target: ts.ScriptTarget.ESNext,
  module: ts.ModuleKind.ESNext, moduleResolution: ts.ModuleResolutionKind.Bundler, experimentalDecorators: true, types: [] };
for (const candidate of ["tsconfig.json", "frontend/tsconfig.json"]) {
  const file = `${base}/${candidate}`;
  if (!fs.existsSync(file)) continue;
  const config = ts.readConfigFile(file, ts.sys.readFile).config?.compilerOptions ?? {};
  if (config.paths) {
    options.paths = config.paths;
    options.baseUrl = path.posix.join(path.posix.dirname(file), config.baseUrl ?? ".");
    break;
  }
}
const program = ts.createProgram(files, options);
const checker = program.getTypeChecker();
const relative = (file) => path.posix.relative(base, file);
const lineOf = (source, position) => source.getLineAndCharacterOfPosition(position).line + 1;
const results = [];

function declarationOf(nameNode) {
  let symbol = checker.getSymbolAtLocation(nameNode);
  if (symbol && symbol.flags & ts.SymbolFlags.Alias) symbol = checker.getAliasedSymbol(symbol);
  return symbol?.valueDeclaration ?? symbol?.declarations?.[0];
}
function isFunctionLike(node) {
  while (node && (ts.isParenthesizedExpression(node) || ts.isAsExpression(node))) node = node.expression;
  return node && (ts.isArrowFunction(node) || ts.isFunctionExpression(node));
}
// Definitions with a body or a top-level value. Parameters, state setters and the like are "local".
function classify(declaration) {
  if (ts.isFunctionDeclaration(declaration) || ts.isClassDeclaration(declaration) || ts.isMethodDeclaration(declaration)) return "project";
  if (ts.isVariableDeclaration(declaration)) {
    const top = ts.isSourceFile(declaration.parent.parent.parent);
    const value = declaration.initializer;
    if (isFunctionLike(value) || (top && value && (ts.isCallExpression(value) || ts.isNewExpression(value)))) return "project";
  }
  if ((ts.isPropertyAssignment(declaration) || ts.isPropertyDeclaration(declaration)) && isFunctionLike(declaration.initializer)) return "project";
  return "local";
}
function record(node, callee) {
  const nameNode = ts.isPropertyAccessExpression(callee) ? callee.name : ts.isIdentifier(callee) ? callee : null;
  if (!nameNode) return;
  const source = node.getSourceFile();
  const entry = { path: relative(source.fileName), line: lineOf(source, nameNode.getStart()), name: nameNode.text, status: "unknown" };
  const declaration = declarationOf(nameNode);
  if (declaration) {
    const home = declaration.getSourceFile();
    if (!home.fileName.startsWith(base) || home.isDeclarationFile) entry.status = "external";
    else {
      entry.status = classify(declaration);
      entry.target = relative(home.fileName);
      entry.target_line = lineOf(home, (declaration.name ?? declaration).getStart());
    }
  }
  results.push(entry);
}
function walk(node) {
  if (ts.isCallExpression(node) || ts.isNewExpression(node)) record(node, node.expression);
  else if ((ts.isJsxOpeningElement(node) || ts.isJsxSelfClosingElement(node)) && !/^[a-z]/.test(node.tagName.getText())) record(node, node.tagName);
  ts.forEachChild(node, walk);
}
for (const file of files) { const source = program.getSourceFile(file); if (source) walk(source); }
fs.writeFileSync(out, JSON.stringify(results));
