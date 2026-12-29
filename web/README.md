# Website

The part of CodeTrace that people see. Next.js, React, TypeScript and Tailwind CSS.

## Start it for development

The [server](../server/README.md) has to run first, with `ORIGIN=http://localhost:4180`.

```powershell
npm ci
npm run dev
```

Then open http://localhost:4180. `API_URL` says where the server is, if not at `http://127.0.0.1:8100`.

## Where things are

| Folder           | What it holds                                                                                          |
| ---------------- | ------------------------------------------------------------------------------------------------------ |
| `src/app`        | One folder for each address. `projects/[id]/plan/page.tsx` is `/projects/…/plan`                       |
| `src/components` | Parts that pages share. `ui.tsx` has the buttons, fields and dialogs                                   |
| `src/lib`        | Logic without a screen: the connection to the server, texts, colours of code, the architecture picture |
| `src/proxy.ts`   | Runs before every page and sets the security rules                                                     |
| `tests/unit`     | Tests of `src/lib`                                                                                     |
| `tests/e2e`      | A browser that uses the whole website like a person                                                    |

## Checks

```powershell
npm run types
npm run lint
npm test
```

The end-to-end test needs everything running. It uses the Edge of your computer:

```powershell
$env:API_URL = 'http://127.0.0.1:8100'; npm run build
node tests/e2e/serve.mjs
```

In other windows: the API, both workers with `OLLAMA_URL=http://127.0.0.1:11999`, and `node tests/e2e/fake-ai.ts`. Then:

```powershell
npm run e2e
```

It creates two accounts, imports a project, takes a quiz and an interview, and deletes everything again. On every page it also checks light and dark colours, a phone, and the rules for screen readers (WCAG 2.2 AA, as far as a program can check them). With `SHOTS=folder` it saves a picture of each page, and `PROJECT_ZIP` uses another project.

## Decisions

- **The marker.** Yellow means "this line proves it". It is used for nothing else, except for what you choose yourself.
- **No HTML from a project.** Code is coloured into React elements, never into HTML. A strict content security policy only runs our own scripts.
- **No tracking, no fonts or scripts from other servers.** The browser only talks to CodeTrace.
- **Few packages.** SWR for loading, lowlight for colours, lucide for icons. The parts in `ui.tsx` are our own.
