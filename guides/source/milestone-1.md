# The project map

<p class="lead" markdown="1">Milestone 1 of the interview platform: how `codetrace` reads a project, where each part of its code is, and why it works that way.</p>

<div class="box" markdown="1">
**In short.** `codetrace` reads a project's source code and builds a map of it. The map says which button calls which function, which request that sends, which backend route answers, what runs before it, and what changes in the database. It uses no AI and never runs the project. Every link in the map has a file and a line as proof.

Milestone 2 uses this map to write questions with proven answers. Milestone 3 will use it to check what an AI says about the project.
</div>

**How to use this guide.** Read sections 1 to 3 first for the whole picture. Then read sections 4 to 10 with the code open beside you: each one explains one step. Section 12 has the design questions an interviewer is likely to ask. Section 13 lists every function.

Code places look like this: [[web.py:Web.connect]]. That means the file `web.py`, line {{line web.py Web.connect}}, inside `analyzer/src/codetrace/`. Line numbers are those of the code after the security check on 24 December 2026.

CONTENTS

## 1. What it does {: #what .new }

This guide uses one small example: a shop with a React frontend, an Express backend and a MongoDB database. It is in `guides/source/example/`. Here is what the tool prints for one of its routes:

::: output flow | POST /api/orders

Read it from top to bottom, and it tells the story of one click:

1. In the `Cart` screen, a click runs `buy`.
2. `buy` calls `placeOrder`, which sends `POST /api/orders`.
3. On the server, `protect` runs first. It checks the login.
4. Then the handler, `createOrder`, runs. It calls `takeStock`.
5. Two things change in the database: `Order` and `Product`.

No single file contains this story. It is spread over eight files, and the tool joined them.

### The main rule: never guess

Every link gets one of three results:

| Result | Meaning | Can it be an answer in a quiz? |
|---|---|---|
| `exact` | Proven through scope, an import or a declared type | Yes |
| `likely` | A good match, but something isn't certain | No |
| unresolved | Not linked. The reason is stored | No |

A wrong link would later become a wrong answer, and a student might repeat it in an interview. So a gap is better than a guess.

## 2. Where the code is

Everything is in the folder `CodeTrace`:

| Folder | What it holds |
|---|---|
| `analyzer/src/codetrace/` | The program itself |
| `analyzer/tests/` | Small automatic tests |
| `analyzer/eval/` | Accuracy checks against independent tools |
| `docs/` | Research, design and accuracy reports |
| `guides/` | These guides |

These are the files of the program that belong to Milestone 1:

| File | Lines | Job |
|---|---|---|
| `cli.py` | {{lines cli.py}} | The `codetrace` command |
| `ingest.py` | {{lines ingest.py}} | Step 1: open a folder, ZIP or GitHub link safely |
| `isolate.py` | {{lines isolate.py}} | Runs the steps below in a process that can be stopped |
| `discover.py` | {{lines discover.py}} | Step 2: choose the files worth reading |
| `languages/base.py` | {{lines languages/base.py}} | Step 3: what all language readers share |
| `languages/python.py` | {{lines languages/python.py}} | Step 3: read Python |
| `languages/javascript.py` | {{lines languages/javascript.py}} | Step 3: read JavaScript and TypeScript |
| `languages/java.py` | {{lines languages/java.py}} | Step 3: read Java |
| `facts.py` | {{lines facts.py}} | The data that step 3 produces |
| `resolve.py` | {{lines resolve.py}} | Step 4: work out what each name refers to |
| `web.py` | {{lines web.py}} | Step 5: find routes and requests, and match them |
| `urls.py` | {{lines urls.py}} | Step 5: compare addresses |
| `database.py` | {{lines database.py}} | Step 6: find reads, writes and deletes |
| `flows.py` | {{lines flows.py}} | Step 7: join everything into one path per request |
| `analyze.py` | {{lines analyze.py}} | Runs steps 2 to 6 in order |
| `model.py` | {{lines model.py}} | The data types of the finished map |

`reach.py`, `matching.py`, `questions.py`, `screens.py`, `parts.py`, `drills.py`, `quiz.py` and `syntax.py` belong to Milestone 2 and have their own guide. `report.py`, `study.py` and `guide.py` are in the guide of Milestone 4, `walk.py` and `learn.py` in that of Milestone 7.

## 3. The whole idea

::: figure pipeline.svg

The work has two halves, and this split is the most important design decision in the program.

**First, each file is read alone.** The reader only writes down what it sees: “line 5 calls something named `placeOrder`”. It can't know what `placeOrder` is, because that is defined in another file. What one file says is called its *facts*.

**Then all files are looked at together.** Now the program can answer “which function is `placeOrder`?”, because it has the facts of every file.

This split has three benefits:

- Only step 3 depends heavily on the language. Python, JavaScript and Java all produce the same kind of facts, so the later steps can share most of their code.
- A mistake is easy to locate: either a fact is wrong, or a connection is.
- If one file changes, only that file has to be read again. Milestone 2 depends on this.

### The data types

The finished map is a `Project` ([[model.py:Project]]). It holds lists of these:

| Type | One item is | Example from the shop |
|---|---|---|
| `Symbol` | A file, class, function or variable | `Cart.buy` |
| `Edge` | A link from one symbol to another | `Cart.buy` calls `placeOrder` |
| `Route` | A backend address | `POST /api/orders` |
| `HttpCall` | A request in the frontend | `placeOrder` sends `POST /api/orders` |
| `DbOp` | A database operation | `createOrder` writes `Order` |
| `Unresolved` | A call that couldn't be linked | with a reason |

In computer science terms the map is a *directed graph*: symbols are the nodes and edges are the arrows.

::: code model.py | Symbol
::: code model.py | Edge

A symbol's `id` is its file, then `::`, then its full name. So the function `buy` inside `Cart` is `client/Shop.jsx::Cart.buy`. The id is unique, so two functions with the same name in different files never get mixed up.

An edge stores its `path` and `line`. That is the proof shown to the user later.

### The order of the steps

`_connect` in [[analyze.py:_connect]] runs the second half:

::: code analyze.py | _connect | def _connect | web.http_calls

The line that builds `edges` uses a dictionary to remove duplicates: two links with the same start, end, kind and line are kept only once.

## 4. Step 1: import the project safely

**File:** `ingest.py`. **Start reading at:** [[ingest.py:open_project]].

The input comes from a stranger, so it may be an attack. This step has one job: put the files in a folder without harming the computer. Nothing in the project is ever executed.

### ZIP files

`extract_zip` ([[ingest.py:extract_zip]]) defends against these known tricks:

| Attack | What it does | Defence |
|---|---|---|
| Path traversal (“zip slip”) | A file named `../../evil.py` lands outside the folder | Every path is checked twice: by its text, and by where it really ends up |
| ZIP bomb | A tiny ZIP unpacks to huge files | Bytes are counted while they are written. The limit is 200 MB |
| False sizes | The ZIP says a file is small when it isn't | The size in the ZIP is never trusted |
| Symbolic link | A “file” that points to your private files | Links are skipped |
| Special Windows names | `CON` or `NUL` can hang a program | Files with such names are left out |
| Damaged ZIP | Broken data crashes the program | It is refused with a clear message |

This is the part that counts real bytes:

::: code ingest.py | extract_zip | # Sizes in the ZIP header | out.write

`"xb"` means “create a new file, and fail if it already exists”. So one entry in a ZIP can never overwrite another.

`_safe_path` ([[ingest.py:_safe_path]]) checks each name. One detail is easy to miss: Windows ignores dots and spaces at the end of a name, so two dots with a space after them can be as dangerous as `..` alone.

### GitHub links

`github_archive` ([[ingest.py:github_archive]]) never uses the user's text as an address. It checks the link against a strict pattern, takes out the owner and the project name, and builds a new address from those two. A trick such as `https://github.com.evil.com/a/b` doesn't fit the pattern, so it is refused.

GitHub offers every project as a ZIP. So a link becomes a ZIP file, and all the checks above protect it too. The download counts bytes and time while it runs:

::: code ingest.py | fetch_github | with opener.open | out.write

GitHub passes the request on to a second address. `_GitHubOnly` ([[ingest.py:_GitHubOnly]]) follows it only if it still belongs to GitHub. Otherwise a stranger could try to make a server open a private address inside its own network.

The folder is temporary. `open_project` uses `try … finally`, so the copy is deleted even if something fails in between.

### A process that can be stopped {: .new }

**File:** `isolate.py`. **Start reading at:** [[isolate.py:run_limited]].

Even a small file can be written to keep a program busy for hours. You can't find every such trick in advance. So the steps after the import run in a second process, and the first one only watches it:

::: code isolate.py | run_limited | while not receiver.poll | reply = json.loads

If the second process takes more than 3 minutes or 2 GB of memory, or crashes, it is stopped and the user gets a clear message. The result comes back as JSON, because JSON can only hold data. Python's own format, pickle, could run code while it is being read.

All the attacks that were tried are in `docs/05-security.md`.

## 5. Step 2: choose the files

**File:** `discover.py`. **Start reading at:** [[discover.py:discover]].

A student's project may have 40 files of their own and 30,000 files of libraries. Reading libraries would be slow, and nobody is interviewed about them. So this step skips:

- folders such as `node_modules`, `venv`, `dist` and `.git`
- any folder with a `pyvenv.cfg` file, because that is a Python environment whatever its name is
- files over 1 MB, minified files and `.d.ts` files
- languages that aren't supported yet

Skipped source files are written down with a reason, so the user can see what is missing.

How does it know that a file is minified? Normal code has many short lines. If a file is over 20,000 bytes and has fewer than 40 line breaks in its first 20,000 bytes, it is minified:

::: code discover.py | _skip_reason

Three kinds of settings files are read too, because they change what the code means: `package.json`, `tsconfig.json` and Spring's `application.properties` or `.yml`. Spring's files often hold database passwords. So only the address prefix is kept, and the rest is thrown away at once.

## 6. Step 3: read each file

**Files:** `languages/`. **Start reading at:** [[languages/base.py:Extractor]], then [[languages/python.py:_Python.visit_call]], which is the easiest.

### From text to a tree

Searching text for `placeOrder(` would be simple, but it would also find comments, strings and other functions with a similar name. So the program first turns the text into a *syntax tree*. This is done by Tree-sitter, a free library that is used in many code editors. For `await placeOrder(items)` the tree is:

::: figure tree.svg

Tree-sitter has two useful properties. It works for all four languages, and it doesn't give up when a file has a syntax error.

### Walking the tree

The reader visits each node. For each type of node it looks for a method with a matching name. A `class_definition` goes to `visit_class_definition`, an `assignment` goes to `visit_assignment`, and so on:

::: code languages/python.py | _Python.visit

This is the *visitor pattern*. `getattr` finds the method by its name. If there is no method for a node, the reader just looks at the node's children. So a new kind of syntax needs only one new method.

`scope` says which function or class the reader is inside. That is how a call is recorded as “written in `Cart.buy`”.

### What is written down

Each file produces one `FileFacts` ([[facts.py:FileFacts]]). These are the real facts from a file of the example:

::: example client/Shop.jsx
::: output calls | client/Shop.jsx
::: output facts | client/Shop.jsx

Look at line 7. `onClick={buy}` isn't a call: the function is passed on, and React calls it later. It is recorded with the kind `event`. Without this, the map would not know that a click starts `buy`.

A `Call` ([[facts.py:Call]]) keeps what stands before the last dot in `receiver`, and the last part in `name`. For `api.post("/orders")` the receiver is `("api",)` and the name is `post`.

### What is special in each language

| Language | Special case | Where |
|---|---|---|
| JavaScript | Functions made by a wrapper, such as `asyncHandler(async (req, res) => …)` | [[languages/javascript.py:_JavaScript.define]] |
| JavaScript | Route handlers written directly in the route | [[languages/javascript.py:_JavaScript.visit_call_expression]] |
| JavaScript | Two export systems: `export` and `module.exports` | [[languages/javascript.py:_JavaScript.export_value]] |
| JavaScript | JSX: `<Cart />` and `onClick={buy}` | [[languages/javascript.py:_JavaScript.visit_jsx_attribute]] |
| Python | Decorators, which hold the routes of Flask and FastAPI | [[languages/python.py:_Python.visit_decorated_definition]] |
| Python | `Depends(f)`: FastAPI calls `f` by itself | [[languages/python.py:_Python.visit_call]] |
| Java | Annotations such as `@GetMapping` | [[languages/java.py:_Java.read_annotations]] |
| Java | Several methods with the same name | [[languages/java.py:_Java.visit_method_declaration]] |

### Text with unknown parts

Addresses are often built from pieces: `` `/users/${id}` ``. The reader keeps the pieces apart as `[("s", "/users/"), ("v", "id")]`. Here `s` means fixed text and `v` means a variable. Step 5 uses this to compare addresses even when a part is unknown.

## 7. Step 4: connect names to definitions

**File:** `resolve.py`. **Start reading at:** [[resolve.py:Resolver.resolve]], then [[resolve.py:Resolver.resolve_chain]] and [[resolve.py:Resolver.lookup]].

This is the heart of the program. It answers one question: **when the code says `placeOrder`, which definition is that?**

### One name, step by step

Take line 5 of `Shop.jsx`: `await placeOrder(items)`, inside `Cart.buy`.

1. `lookup` starts inside `Cart.buy`. Is `placeOrder` a local name there? No.
2. It moves out to `Cart`. Not there either.
3. It moves out to the file. `placeOrder` is an import from `"./api"`.
4. `find_js` turns `"./api"` into a real file by trying endings: `client/api.ts`, `client/api.tsx`, then `client/api.js`. The last one exists.
5. `exported` asks `client/api.js` what it exports under the name `placeOrder`.
6. The answer is the symbol `client/api.js::placeOrder`. Proven.

This is the way the language itself finds a name: from the inside out. That is why the result is a proof and not a similarity.

::: code resolve.py | Resolver.lookup

The line with `is_type` handles a difference between languages. In Python and JavaScript, a method can't use another method of its class by its plain name: it needs `self.` or `this.`. In Java it can. So class scopes are only searched for Java.

### The possible answers

The result is a `Target` ([[resolve.py:Target]]):

| Kind | Meaning | Example |
|---|---|---|
| `symbol` | A definition in this project | `placeOrder` |
| `instance` | An object of a class in this project | `service` after `service = OrderService()` |
| `module` | A whole file | `import models` |
| `external` | Something from a library | `axios` |
| `local` | A local variable with an unknown value | `items` |
| `unknown` | It exists, but its meaning isn't certain | `data.user` |

`None` means that the name wasn't found at all.

### Objects and methods

`self.service.save()` is harder, because `save` belongs to whatever `self.service` is. `resolve_chain` works through it one part at a time:

1. `self` is an object of the class around this method.
2. `service` is a member of that class. Its type is known if the code says `self.service = OrderService()` or declares a type.
3. `save` is then looked up in `OrderService`, and in its parent classes if needed.

If the type isn't known, the answer is `unknown`. The program does **not** look for “any class with a `save` method”. That would often be right, and sometimes wrong.

::: code resolve.py | Resolver.value_of

Two details here are worth understanding:

- **`reassigned`**: if a variable is given a value twice, its type isn't certain, so the program stops.
- **`_open`**: for `x = x.next()`, finding the type of `x` needs the type of `x`. That would loop forever. The set `_open` remembers what is being worked out right now, and stops the loop.

### Finding files

An import in JavaScript can be a relative path, a shortcut from `tsconfig.json`, the usual `@/` shortcut or another package in the same repository. `find_js` ([[resolve.py:Resolver.find_js]]) tries them in that order.

Python is less clear, because the start folder isn't written anywhere. `find_python` ([[resolve.py:Resolver.find_python]]) finds every file whose path ends with the imported name. If there are several, it prefers one that starts outside a package, and then the one closest to the file that imports it.

### Java methods with the same name

Java allows `save(User)` and `save(Order)` in one class. `pick_overload` ([[resolve.py:Resolver.pick_overload]]) compares the number of arguments, then their types. If that doesn't leave exactly one, it answers `unknown`.

## 8. Step 5: find routes and requests

**Files:** `web.py` and `urls.py`. **Start reading at:** [[web.py:Web.run]].

The frontend and the backend never call each other directly. They only share an address, such as `/api/orders`. This step finds the addresses on both sides and matches them.

### The full address of a route

In `orderRoutes.js` the route is only `/`. The rest comes from another file:

::: example server/index.js
::: figure mounts.svg

The program follows these steps:

1. `find_routers` ([[web.py:Web.find_routers]]) finds the variables that hold an app or a router.
2. `find_mounts` ([[web.py:Web.find_mounts]]) finds each place where a router is attached, with its prefix and the checks in front of it.
3. `placements` ([[web.py:Web.placements]]) walks from the router up to the app, and collects prefixes and checks on the way.
4. `add_route` ([[web.py:Web.add_route]]) stores the result as a `Route`.

::: code web.py | Web.placements

It calls itself for the parent of each mount, so routers inside routers work at any depth. `seen` stops it if two routers are attached to each other. The result is a list, because one router can be attached in two places. Then each route has two addresses.

`if at < line` matters too. In Express, `app.use(protect)` only protects routes that are registered **after** it.

**When is a route only `likely`?** When no app is found above the router, because a prefix may then be missing. The same is true when part of the address isn't fixed text.

### How each framework is read

| Framework | A route looks like | Where |
|---|---|---|
| Express | `router.get("/x", check, handler)` | [[web.py:Web.express_routes]] |
| FastAPI, Flask | `@router.get("/x")` above a function | [[web.py:Web.python_routes]] |
| Spring | `@GetMapping("/x")` above a method | [[web.py:Web.spring_routes]] |
| Next.js | The name of the file, such as `app/api/x/route.ts` | [[web.py:Web.next_routes]] |

If something runs before the handler but can't be identified, it is stored in the route's `gaps`. Milestone 2 uses this: it asks no question about the checks of a route that has gaps.

### Requests in the frontend

`read_request` ([[web.py:Web.read_request]]) recognises `fetch`, axios and axios instances. In the example, `api` is made by `axios.create({ baseURL: "/api" })`, so `api.post("/orders")` becomes `POST /api/orders`.

Many projects put `fetch` in a helper function, such as `request(url, options)`. The address in it is only a parameter, so it says nothing. `record` ([[web.py:Web.record]]) notices this and marks the function as a *wrapper*. Then every call to the wrapper is treated as a request with the address given there. This is repeated for up to three more levels of wrappers.

### Matching the two sides

Both addresses are split into segments, and every parameter becomes `{}`. So `/users/:id`, `/users/{id}` and `/users/${userId}` all become `users`, `{}`.

::: code urls.py | matches

A fixed segment that is equal gives two points, and a parameter on both sides gives one. A route parameter also accepts a fixed value, such as `42`, but earns no point for it. Then `connect` ([[web.py:Web.connect]]) takes the route with the highest score:

- One best route and nothing uncertain: the link is `exact`.
- No match, but one route fits when a prefix is ignored: the link is `likely`. A proxy can hide such a prefix.
- Two routes with the same score: no link, and a note says why.

## 9. Step 6: find database operations

**File:** `database.py`. **Start reading at:** [[database.py:Database.run]].

This step looks at every call again and asks if it reads, writes or deletes data. Each library has its own signs:

| Library | Sign | Where |
|---|---|---|
| Any SQL | Text that starts with `SELECT`, `INSERT`, `UPDATE` … | [[database.py:Database.sql]] |
| SQLAlchemy, Django, PyMongo | `select(User)`, `User.objects.filter()`, `users.insert_one()` | [[database.py:Database.python]] |
| Prisma, Mongoose, Sequelize, Supabase | `prisma.user.create()`, `User.find()` | [[database.py:Database.javascript]] |
| Spring Data, MyBatis | A method on a `Repository<User>` or a `@Mapper` | [[database.py:Database.java]] |

A name isn't enough. `find` is also a method of ordinary lists: `items.find(…)`. So for Mongoose, the program first checks that the thing before the dot really is a model:

::: code database.py | Database.document_model

It resolves the name with step 4, goes to the definition, and looks at how it was made. Only something like `mongoose.model("Order", …)` counts.

`made_from` ([[database.py:Database.made_from]]) handles documents. After `const user = await User.findById(id)`, the call `user.save()` is a write to `User`.

## 10. Step 7: put the map together

**Files:** `analyze.py`, `flows.py` and `cli.py`.

### Links

`_call_edges` ([[analyze.py:_call_edges]]) goes through every recorded call. It asks the resolver for the target, and creates an `Edge` or an `Unresolved` entry:

::: code analyze.py | _call_edges | for facts in resolver | project.unresolved.append

### Interfaces

In Java and TypeScript, code often calls an interface, while the real work is in a class that implements it. `_implementations` ([[analyze.py:_implementations]]) adds a link from the interface method to each implementation, so the flow doesn't stop at the interface.

### One path per request

`build_flows` ([[flows.py:build_flows]]) uses two classic graph algorithms:

- **Depth-first search, forwards.** `_walk` starts at the handler and follows the links in the order of the source. So the steps are listed in the order you would read them. Each function is visited once.
- **Breadth-first search, backwards.** `_path_from_screen` starts at the function that sends the request. It goes back through callers until it reaches the component where it all started.

::: code flows.py | _walk

The flow then collects every database operation of the functions it visited. That is the output you saw in section 1.

### The command

`main` ([[cli.py:main]]) reads the options and prints the result. The work itself is in `read_map` ([[cli.py:read_map]]), which runs in the separate process. Try it from the `analyzer` folder:

```powershell
uv run codetrace ..\guides\source\example --route "POST /api/orders"
```

## 11. How it was tested

### Small tests

93 of the automatic tests cover this milestone. Each one gives the program a few lines of code and checks the result. Run all of them with `uv run pytest`.

| File | Checks |
|---|---|
| `tests/test_ingest.py` | Attacks through ZIP files and links |
| `tests/test_isolate.py` | Limits on time and memory, crashes and hostile code |
| `tests/test_python.py` | Python, Flask and FastAPI |
| `tests/test_javascript.py` | JavaScript, TypeScript, Express, Next.js and requests |
| `tests/test_java.py` | Java and Spring |
| `tests/test_database.py` | Database operations |

### Comparison with independent tools

Small tests only show that the code does what its author expected. So the links were also compared with three tools that share no code with this one: the TypeScript compiler, the Java compiler, and Jedi for Python. The scripts are in `analyzer/eval/`, and `run.sh` runs them all.

There were three rounds with six public projects each. After every round the mistakes were fixed. That means only the **first run** of a round is a fair test, because those projects had never been seen.

| | Links that are correct | Links that were found |
|---|---|---|
| Round 3, first run | 1,814 of 1,819 (99.7%) | 1,785 of 1,823 (97.9%) |

The first number is called *precision* and the second *recall*. Precision matters more here, because of the rule “never guess”.

### Attacks

`analyzer/eval/attack.py` damages real files, projects and ZIPs at random and checks that nothing crashes. This is called *fuzzing*. It found that one unfinished JavaScript function stopped the whole analysis, which the small tests had missed.

### Limits

- Django's URL files, GraphQL, NestJS, Vue and Svelte are not supported yet.
- Python is the weakest language. Without declared types, a call such as `user.save()` often stays unresolved.
- The other tools can't resolve everything either, so 97.9% is a best case.
- Most test projects are well known and tidy. A student's project may be messier.

All numbers are in `docs/03-analyzer-accuracy.md`.

## 12. Questions you may be asked

### Why not just give the code to an AI?

An AI can describe code well, but it sometimes invents links that don't exist. For a quiz, every answer must be right. This program gives the same result each time, costs nothing to run, and can show the line that proves each link.

### Why Tree-sitter and not the real compiler of each language?

Compilers need the project's libraries and settings, and may fail without them. Tree-sitter reads one file at a time, needs no installation of the project, and works for all four languages. The cost is that the connecting step, `resolve.py`, had to be written by hand.

### Why not search with regular expressions?

They can't tell a call from a comment or a string, and they don't know about scope or imports. A few regular expressions are used for simple, flat text, such as SQL and addresses.

### How do you avoid endless loops?

In three ways. `_open` stops a type that depends on itself. `seen` stops routers and functions that lead back to themselves. And there are fixed depth limits, such as `MAX_DEPTH = 12`, for imports that are passed on again and again.

### What happens when the program doesn't know?

It says so. The call goes into `unresolved` with a reason, or the route becomes `likely`. Nothing uncertain is used as an answer later.

### How is it made safe for uploads from strangers?

It never runs the uploaded code. It checks every path, counts real bytes, ignores links, and only accepts a strict form of GitHub link. Then it reads the project in a separate process with limits on time and memory. The whole threat table is in section 4.

### What was a hard bug?

Crashes and missing links came from ordinary code, not from strange code. For example, `df = df.dropna()` made the type of `df` depend on itself, and the program ran until it crashed. It was found on a project it had never seen, which is why testing on unseen projects matters.

### How much of this did you write yourself?

Answer this one honestly. The code was written with Claude, an AI assistant. What counts then is that you can explain it, find things in it and change it. A good way to get there is to add something small yourself, such as a new library in `database.py`, together with a test.

### What would you improve next?

Lock the separate process in a container without network access, and add Django's URL files.

## 13. Every function, by file {: #reference .new }

The number is the line where the function starts. The files are in `analyzer/src/codetrace/`. Names that start with `_` are only used inside their own file.

::: reference model.py facts.py ingest.py isolate.py discover.py analyze.py languages/__init__.py languages/base.py languages/python.py languages/javascript.py languages/java.py resolve.py urls.py web.py database.py flows.py cli.py
