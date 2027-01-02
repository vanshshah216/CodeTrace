# http
needs: webapp, json

## start
When two computers want to talk, they need common rules, just like people need a common language. On the web, these rules are called **HTTP**. They say how a question and an answer have to look. The `s` in `https` means that the conversation is encrypted, so that nobody on the way can read it.

A **request** has four parts. The method says what should be done (`GET`, `POST` and so on). The address says with what. The **headers** are remarks on the envelope, for example who is asking and in which format the content is written. And the body is the content itself. A `GET` usually has none.

A **response** begins with a number, the status code. Then come headers again, and the body with what you asked for.

## why
Because everybody uses the same rules, any browser can talk to any server. A website that was written in Java, a phone app and a small script in Python all speak HTTP. You can replace one of them without asking the others.

HTTP is also simple on purpose: one question, one answer, finished. The server doesn't have to remember who was there before. That makes it easy to put ten servers next to each other.

## example
The envelope is the headers and the address. The letter inside is the body. The post office only reads the envelope, and that's enough for it to do its work.

The number in the answer is like the first line of an official letter. "Approved" (200), "we have created it for you" (201), "please look at the new address" (301), "you made a mistake in the form" (400), "please show your ID" (401), "you are not allowed to do that" (403), "we don't know this" (404), "we have a problem in our office" (500).

## inside
Before the first request, the two computers shake hands: hello, can you hear me, yes. With HTTPS, they also agree on a secret key, and the server proves with a certificate that it is the right one. This takes a moment, so the connection stays open for more requests.

HTTP forgets everything after each answer. It is *stateless*. So how does a website know that you are logged in? The browser sends a proof with each request, in a cookie or in the header `Authorization`.

You can watch all this yourself. Open the developer tools of your browser with F12, choose "Network" and reload the page. Every line is a request, with its method, number and time. Interviewers are impressed by people who look there first.

## fails
No number at all means that the conversation didn't happen: the server is off, the name is wrong, or the network is gone. A number from 400 says that the request was wrong. A number from 500 says that the server failed. And sometimes everything is fine and simply slow, and then the browser gives up after a while: a timeout.

## simpler
HTTP is polite letter writing between computers: a clear question on the outside, content inside, and an answer that begins with "yes" or "no, because".

## another
Think of ordering by phone from a catalogue. "Good morning, I would like to order" (POST), "number 4711, blue" (address), "my customer number is 88" (header), "please engrave the name Ada" (body). The answer: "It's on its way" (200) or "sold out" (409).

## remember
A request: method, address, headers, body. A response: status code, headers, body.
2xx worked, 3xx look elsewhere, 4xx your mistake, 5xx the server's mistake.
HTTP is stateless: each request has to bring its proof again.
401: I don't know you. 403: I know you, but you may not.

## cards
Q: Which parts does an HTTP request have?
A: Method, address, headers, and often a body.
Q: What is the difference between 401 and 403?
A: 401: the server doesn't know who you are. 403: it knows, but you aren't allowed.
Q: What does "stateless" mean?
A: The server remembers nothing between two requests. Each one brings everything needed.
Q: What does HTTPS add?
A: Encryption, and a proof that you are talking to the right server.
Q: Where do you see the requests of a page?
A: In the developer tools of the browser (F12), under "Network".

## check
? A logged-in user wants to delete the order of somebody else. Which number fits?
+ 403 | The server knows who it is, but this isn't allowed. Some servers say 404, so that nobody learns that the order exists.
- 401 | That means: I don't know who you are.
- 200 | That would mean that it worked.
? Why does the browser send the login with *each* request?
+ Because HTTP is stateless | The server doesn't remember the request before.
- Because passwords change all the time | It isn't the password that is sent, but a proof of the login.
- That is a mistake | It is how it is meant to be.

# rest
needs: api, http

## start
An API can be built in any way you like. One developer calls the address `/getProducts`, the next one `/fetch_all_items`, and the third one `/data?action=7`. It works, but nobody can guess anything. **REST** is a style that brings order into it.

The basic idea: the address names a *thing*, and the method says what to do with it. Things are called **resources**, and they are written in the plural. `/products` are all products. `/products/7` is one of them. Then the four methods fit by themselves: `GET /products/7` reads it, `PUT /products/7` changes it, `DELETE /products/7` removes it, and `POST /products` adds a new one.

So `/deleteProduct?id=7` isn't good style: the verb belongs in the method and not in the address.

## why
If you know one REST API, you can guess the next one. That saves reading, questions and mistakes. Programs in between profit as well: a browser knows that a `GET` changes nothing, so it may keep the answer for later or ask again if the connection was bad.

## example
The menu names dishes, not actions. It doesn't say "bring soup", "take soup away" and "reheat soup". It says "soup", and what should happen with it is what you tell the waiter.

`/orders/12/items` is the menu inside the menu: the items of order number 12. You read the address from left to right, like a path to a drawer.

## inside
An important word is **idempotent**. It means: doing it twice has the same result as doing it once. Pressing the button of the lift is idempotent: five presses still bring one lift. `GET`, `PUT` and `DELETE` should be like that. `POST` isn't: two POSTs, two orders.

That is why it matters whether an answer got lost. An idempotent request can simply be repeated.

REST isn't a law or a program. Many APIs follow it only partly, and that's fine. An address like `POST /login` names no thing, and still everybody understands it. An alternative is GraphQL: one single address, and the client describes exactly which fields it wants.

## fails
Typical mistakes: everything is answered with 200, and the error is hidden in the text, so programs don't notice it. A `GET` changes something, and a search engine deletes half of the database by following links. Or a field is renamed, and all old apps break. That's why big APIs have versions, such as `/v1/products`.

## simpler
The address says *what*, the method says *what to do with it*.

## another
Think of folders on your computer. `Photos/Holiday/beach.jpg` is the address of a thing. You can open, copy, rename or delete it. Nobody would call a folder "deletePhoto". Things have names, and actions are separate.

## remember
Addresses name things in the plural: `/products`, `/products/7`.
The method is the verb: GET, POST, PUT, PATCH, DELETE.
Idempotent: twice has the same result as once. POST isn't.
The status code must say the truth, also for errors.

## cards
Q: What is the basic idea of REST?
A: The address names a thing, and the HTTP method says what to do with it.
Q: How does a REST API delete product 7?
A: `DELETE /products/7`.
Q: What does idempotent mean?
A: Doing it several times has the same result as doing it once.
Q: What is the difference between PUT and PATCH?
A: PUT replaces the whole thing. PATCH changes only some of its fields.

## check
? Which address fits REST best for adding a new comment to article 5?
+ `POST /articles/5/comments` | The address names the thing, and POST says that a new one is added.
- `GET /addComment?article=5` | GET must not change anything, and the verb doesn't belong in the address.
- `POST /articles/5/createNewComment` | It works, but "create" is already said by POST.
? The answer to a `PUT /profile` was lost. May the app send it again?
+ Yes, the result is the same | PUT is idempotent: the profile looks the same afterwards.
- No, there would be two profiles | That would be the danger with POST.
- Only after asking the user | That isn't necessary, because nothing can happen twice.

# middleware
needs: api

## start
Many requests need the same preparation. Who is asking? What stands in the body? Should this visit be written down? You could write these lines at the beginning of every handler. With forty handlers, that's forty times the same, and one day somebody forgets it.

Better: a function that runs *before* the handler. It is called **middleware**, because it stands in the middle between the arrival of the request and the answer. Several of them stand one after the other like stations.

Each station has three possibilities. It lets the request go on. It adds something to it, for example the user who is logged in. Or it stops the request and answers itself: "401, please log in first".

## why
Things that concern all requests stand in one place. If the login check changes, you change one function. And you see in the declaration of a route what is protected: `router.post("/", protect, createOrder)` can nearly be read like a sentence: for this request, first `protect`, then `createOrder`.

## example
The stations at the airport are the middleware. The pilot is the handler. Because security has already checked everybody, the pilot can concentrate on flying.

The order matters. A passport control behind the aeroplane door would be pointless. And if somebody finds an entrance without a control, the best security doesn't help. In code this is a route on which somebody forgot `protect`.

## inside
In Express, each middleware gets three things: the request, the response and `next`. `next()` means "go on to the next station". If a middleware neither answers nor calls `next()`, the request hangs forever, and the browser turns its circle.

A middleware often puts its result on the request: `req.user = user`. All later functions can read it there. That's why a handler can use `req.user` although nobody in the handler loaded the user.

Other frameworks have other names for the same idea. FastAPI has dependencies (`Depends`), Spring has filters, Next.js has one file that runs before all pages, and Flask and Django use decorators.

## fails
Wrong order: the login check is registered after the routes and never runs. Forgotten: one route has no check, everything works, and nobody notices the hole. `next()` after an answer was already sent: "Cannot set headers after they are sent".

## simpler
Middleware is the line of people your request has to pass before it gets to the boss.

## another
In a big kitchen, vegetables go through stations: washing, peeling, cutting. The cook gets them finished. If washing discovers something rotten, it is thrown away there and never reaches the cook.

## remember
Middleware runs before the handler and can let through, add something, or stop.
The order decides.
In Express, `next()` passes the request on.
A route without its check works, and that's why nobody notices it.

## cards
Q: What is middleware?
A: A function that runs before the handler of a request, for example to check the login.
Q: What happens in Express if a middleware neither answers nor calls `next()`?
A: The request hangs, and the visitor waits until the browser gives up.
Q: Where does `req.user` come from?
A: A middleware such as a login check put it there before the handler ran.
Q: Why does the order of middleware matter?
A: They run in the order in which they were registered. A check that comes too late protects nothing.

## check
? In `router.delete("/:id", protect, admin, deleteUser)`, a visitor isn't logged in. What runs?
+ Only `protect` | It answers with 401 and doesn't call the next one.
- All three | `protect` stops the request first.
- Only `deleteUser` | The stations run from left to right.
? Why is a check in a middleware better than the same lines in each handler?
+ It stands in one place and is easy to see in the route | Copies are forgotten or become different over time.
- It makes the database faster, because it is asked only once a day | It has nothing to do with the speed of the database.
- Handlers can't check anything | They can. It just isn't good to repeat it everywhere.

# validation
needs: api, json

## start
Everything that comes from outside can be wrong. Somebody makes a typing mistake. An old version of the app leaves out a field. Somebody tries on purpose what happens with a price of minus one. **Validation** means: before the program works with something, it checks whether it looks as expected.

You ask questions such as: Is there a name? Is the number of items a whole number, and is it above zero? Is the e-mail address an e-mail address? Is the text shorter than 500 characters?

You can write these questions yourself with `if`. Or you describe the expected form once, as a **schema**, and a library such as Zod or Pydantic compares everything with it and writes the error messages.

## why
A wrong value rarely hurts where it comes in. It is saved, and three weeks later a report crashes somewhere else, and nobody knows why. If you check at the door, the mistake is found where it arises, and the person who can correct it is still there.

And it is a question of safety. A large part of all attacks sends something the program didn't expect.

## example
The bouncer stands at the door of the club, not at the bar. Once somebody is inside, nobody asks again. That's why the check has to be complete at the entrance.

A bouncer who only looks at people who seem suspicious isn't a bouncer. The nice-looking guest is exactly the one who gets through. And a sign "please only come if you are 18" is the check in the browser: friendly, but nobody has to obey it.

## inside
It is better to describe what is *allowed* than what is forbidden. A list of forbidden things is never complete. "Only letters, digits and hyphens" can't be tricked as easily as "no quotation marks".

Also throw away what you didn't ask for. If somebody sends `{ "name": "Ada", "isAdmin": true }` and your code saves everything it gets, Ada is now an administrator. This attack has a name: mass assignment. A schema lets only the known fields through.

Validation checks the form, not the truth. "2030-02-01" is a correct date, but whether somebody can be born on it is a rule of your project.

## fails
Without a check, the program crashes deep inside with a message nobody understands, or it saves nonsense. With a check that is too strict, real people can't get in: names have hyphens, apostrophes and characters from all alphabets.

## simpler
Look at everything that comes in before you use it. Whatever doesn't fit is sent back with a kind explanation.

## another
A machine for bottles takes only bottles with the right shape and barcode. A shoe is pushed back out. The machine doesn't try to find out what one could do with a shoe. It says "not accepted" and stays intact.

## remember
Never trust data from outside, not even from your own frontend.
Check on the server, at the entrance, before the work begins.
Describe what is allowed, not what is forbidden.
Answer with 400 or 422 and say which field is wrong.

## cards
Q: What does validation mean?
A: Checking data from outside against the expected form before the program uses it.
Q: What is a schema?
A: A description of how data must look: which fields, which types, which limits.
Q: Why is it better to describe what is allowed?
A: A list of forbidden things is never complete.
Q: What is mass assignment?
A: A user sends extra fields, such as `isAdmin`, and the program saves them without looking.

## check
? Your frontend only sends whole numbers above zero. Does the server need to check?
+ Yes | A request can come from any other program.
- No, the frontend takes care of it | Nobody is forced to use your frontend.
- Only on weekends | Attackers don't keep to that either.
? Which rule for a user name is safer?
+ Only letters, digits and `_`, 3 to 20 characters | It says exactly what is allowed.
- Everything is allowed except `<`, `>`, `'` and `"`, because these are the dangerous ones | You will always forget a dangerous character.
- Everything is allowed | Then a name can be ten megabytes long.

# layers
needs: api, database

## start
A small handler can do everything itself: read the request, check rules, ask the database, answer. With 20 lines that is fine. With 300 lines, nobody finds anything any more. So people divide the work into **layers**, each with one job.

The first layer receives: it takes the request apart and builds the answer. It is often called controller, route or view. The second layer decides: here stand the rules of the project, such as "an order needs at least one item". It is often called service. The third layer knows the data: only here are the questions to the database. It is called repository, model or data access.

The rule is: each layer only talks to the one below it. The controller never asks the database directly.

## why
Changes stay where they belong. If you switch from MongoDB to PostgreSQL, only the lowest layer changes. If a phone app is added, it gets a new door, but uses the same rules. And you can test the rules without starting a server or a database.

There is a price: for a simple list, you walk through three files that do nearly nothing. In a small project, two layers or even one can be the better decision. Being able to say *why* you have or don't have layers is worth more in an interview than having them.

## example
The waiter is the controller: he talks to the guests, but doesn't cook. The cook is the service: he knows the recipes and doesn't care whether the order came from table 4 or by phone. The person in the storeroom is the repository: they know where the potatoes are.

If the storeroom is rearranged, only one person has to learn something new. If the waiter ran into the cellar himself each time, every change there would confuse the whole restaurant.

## inside
The things that go from layer to layer should be simple: a user, an order, a number. If the service gets the whole web request, it knows more than it should, and can't be used by anything else than a website.

Errors go the other way. The repository says "not there". The service decides whether this is a problem. And only the controller turns it into the number 404, because only this layer knows that the answer goes to a browser.

## fails
You recognise broken layers by questions to the database in the middle of a page, by the same rule in three handlers, or by a service that sends HTML. Nothing crashes because of that. It only gets harder with every month to change something.

## simpler
One receives, one thinks, one fetches. And everybody only does their own job.

## another
At the doctor's, there is a reception, a doctor and a laboratory. The reception doesn't make diagnoses, and the laboratory doesn't talk to patients. If the laboratory gets new machines, you as a patient don't notice.

## remember
Controller: receives and answers. Service: rules. Repository: data.
Each layer only talks to the next one below.
Layers make changes and tests easier, but cost more files.
For a small project, fewer layers can be right. Know your reason.

## cards
Q: What are the three usual layers of a backend?
A: One that receives requests (controller), one with the rules (service), and one for the data (repository).
Q: What is the advantage of layers?
A: A change stays in one layer, and the rules can be tested without a server or a database.
Q: Where should "product not found" turn into a 404?
A: In the layer that answers the request, because only it knows about HTTP.
Q: What is a drawback of layers?
A: More files and more ways, which isn't worth it for very small projects.

## check
? You exchange the database. Which layer should change?
+ Only the one that knows the data | The others don't know which database there is.
- All of them | Then the separation didn't work.
- The one that answers requests | It never talks to the database directly.
? The rule "only 5 items per order" stands in the website and in the app interface. What is the problem?
+ If it changes, one of the two is forgotten | A rule belongs in one place, the service.
- 5 is too few, because nobody likes to order twice in a row | That is a question for the shop, not for the code.
- Rules belong in the database only | Some can stand there, but the point here is that it exists twice.

# settings
needs: program, front-back

## start
Some values don't belong in the code: the password of the database, the key of the payment service, the address of the server. They differ from computer to computer, and some of them are secret. They are given to the program from outside when it starts. These values are called **environment variables**.

While developing, they often stand in a file called `.env`, line by line: `DATABASE_URL=...`. The code reads them with `process.env.DATABASE_URL` or `os.environ["DATABASE_URL"]`. The code only contains the *name*, and never the value.

The `.env` file must not get into Git. A second file, `.env.example`, shows the names without the values, so that others know what they need.

## why
Code is copied, shared and published. If a password stands in it, everybody who sees the code has the password. On GitHub, programs search all new files for keys, day and night. From publishing a key to its first misuse, it is often only a matter of minutes.

The second reason: the same code should run everywhere. On your laptop with a test database, on the server with the real one. Only the settings are different.

## example
The code is the door, and the environment variable is the number. The door is the same for everybody and can stand in the catalogue. The number is told only to those who live there.

If you once painted the number on the door, washing it off isn't enough, because somebody may have taken a photo. You need a new number. It is the same with a key that was in Git: Git keeps every old version. So you make a new key and delete the old one.

## inside
Environment variables are always texts. `PORT=3000` gives you the text "3000", and `DEBUG=false` gives you the text "false", which counts as true in JavaScript, because it isn't empty. That's a popular trap.

There is a second trap with frontends. What runs in the browser can be read by everybody. So names such as `NEXT_PUBLIC_...` or `VITE_...` mark values that are built into the page. Never put a secret there.

## fails
If a value is missing, the program often starts all the same and fails much later with a strange message, such as "connection to undefined refused". Good programs check at the start whether everything is there, and stop with a clear sentence.

## simpler
Secrets don't go into the code. They stand on a piece of paper that only this one computer gets.

## another
A cookbook says "season to taste". It doesn't say how much salt *you* like. The recipe is the same for all, and each kitchen has its own setting.

## remember
The code holds the name, and the environment holds the value.
`.env` never goes into Git. `.env.example` shows only the names.
A key that was published once must be replaced, not just deleted.
Everything in the frontend is public.

## cards
Q: What is an environment variable?
A: A value that a program gets from outside when it starts, such as a password or an address.
Q: Why must `.env` not get into Git?
A: It holds secrets, and Git keeps every old version, even after you delete the file.
Q: What do you do if a key was published?
A: Make a new one at the service and delete the old one. Removing it from the code isn't enough.
Q: Why must no secret start with `NEXT_PUBLIC_` or `VITE_`?
A: These values are built into the page, and every visitor can read them.

## check
? You accidentally put a key on GitHub and delete it in the next commit. Is everything fine?
+ No, the key is still in the history and must be replaced | Old versions stay readable, and programs search for keys within minutes.
- Yes, because GitHub always shows the newest version of a file only | It is only gone from the newest version.
- Yes, if the project is small | The size doesn't matter to the search programs.
? `DEBUG=false` stands in the settings, but `if (process.env.DEBUG)` is true. Why?
+ The value is the text "false", and a text that isn't empty counts as true | You have to compare: `=== "true"`.
- The setting wasn't read, because the program was started before the file had been saved | Then it would be `undefined` and count as false.
- `if` doesn't work with settings | It does, but the value is a text.

# dependencies
needs: classes, reading

## start
A function that saves orders needs a database. It could open the connection itself. Then it is tied to exactly this database forever. Or somebody hands it the connection: `saveOrder(database, order)`. Then the function doesn't care which one it is.

This simple idea has a big name: **dependency injection**. A dependency is something you need. Injection means that it is given to you from outside, instead of you getting it yourself.

Frameworks do the handing over for you. In FastAPI, you write `db = Depends(get_db)`, and in Spring, you write what you need into the constructor of a class. When the request comes, the framework brings the right thing.

## why
The biggest advantage shows in tests. You don't want to send a real e-mail or take real money each time a test runs. If the mail service is handed over, the test hands over a fake one that only remembers what it should have sent.

It also shows honestly what a function needs. If ten things have to be handed over, it probably does too much.

## example
The chef is your function, the oven is the database. A chef who builds the oven himself is a bad idea: he can only cook where he has built one.

If the kitchen provides an oven, he can cook anywhere. For a practice run, there is a toy oven that gets warm but uses no electricity. In code, this toy oven is called a mock.

## inside
A framework with dependency injection has a kind of storeroom, the container. It knows recipes: "if somebody needs a database connection, make it like this". When a function asks for something, it looks whether there is already one, creates it if not, and hands it over. If that thing itself needs something, this is done first.

In FastAPI, a dependency can also clean up. Everything after `yield` runs when the answer is finished, for example closing the connection.

## fails
If A needs B and B needs A, nobody can be built first. The framework then complains about a circular dependency. Usually this means that the two should be one, or that a third part is missing. Another problem is too much magic: you see a value and don't know where it comes from.

## simpler
Don't fetch your tools yourself. Let somebody hand them to you. Then they can hand you a practice tool, too.

## another
A pianist doesn't bring a piano to each concert. The hall provides one. For practising, an electric piano is enough. The pianist plays the same piece on both, because both have the same keys.

## remember
A dependency is something that code needs to do its job.
Injection: it is handed over from outside instead of being created inside.
The best reason: in tests, you can hand over a fake one.
`Depends`, `@Autowired` and constructor parameters are ways to do it.

## cards
Q: What is dependency injection?
A: Code gets what it needs from outside, instead of creating it itself.
Q: What is its biggest advantage?
A: In tests, you can hand over a replacement, for example a fake mail service.
Q: What is a mock?
A: A replacement for a real part that is used in tests and only pretends to do the work.

## check
? A function creates its own connection to the real database. What gets difficult?
+ Testing it without the real database | It can't be given another one.
- Reading its name, because it stands far away from the connection | The name has nothing to do with it.
- Calling it twice | That works, it just opens a connection each time.
? What does `db = Depends(get_db)` in FastAPI mean?
+ FastAPI calls `get_db` and hands its result to the function | The function doesn't have to know how the connection is made.
- The database depends on this function, and starts only when somebody calls it | It is the other way round.
- The function runs only if the database is empty | It is only about handing something over.

# realtime
needs: http

## start
With normal requests, only the client can begin a conversation. The server can't call and say "there is a new message for you". For a chat, that's a problem.

The simple solution is to ask again and again: "Anything new? Anything new?" This is called **polling**. It works, but most answers are "no", and between two questions nobody notices anything.

A **WebSocket** is a connection that stays open. After a short handshake, both sides can send whenever they like. A new message reaches you in the same moment, without you asking. Libraries such as Socket.IO make this comfortable and connect again by themselves if the line breaks.

## why
For chats, games, live scores, or several people writing in the same document, a delay of a few seconds is too long, and thousands of useless questions cost the server a lot. For a page that changes once an hour, however, a WebSocket is too much. There, polling once a minute is the better decision, because it is simpler.

## example
The letter is the normal request. You write, you wait, you get an answer, finished. The phone call is the WebSocket. It costs something to keep the line open, but each side can speak at any time.

If a company has 10,000 open phone calls at the same time, it needs a big switchboard. The server does too: each open connection takes up a little memory, even if nobody says anything.

## inside
A WebSocket begins as a normal HTTP request with the wish "please upgrade". If the server agrees, the same connection becomes a WebSocket.

It gets difficult with several servers. Ada is connected with server 1 and Bo with server 2. If Ada writes, server 1 doesn't know Bo. So the servers need a common channel, often Redis, through which they tell each other: "message for Bo". This is called pub/sub: some publish, others subscribe.

An open connection also has to be protected. Check at the beginning who it is, and with each message whether this person may do it.

## fails
Connections break without anybody noticing, for example in a tunnel. So both sides regularly send a small "still there?". After a break, messages may be missing. A good chat asks after connecting again: "what did I miss since message 512?"

## simpler
A normal request is asking. A WebSocket is staying on the phone.

## another
You wait for a parcel. Polling: you go to the door every five minutes. WebSocket: there is a doorbell. As soon as the parcel is there, it rings. A bell is better, but somebody has to install it, and it needs electricity.

## remember
With HTTP, only the client can begin. With a WebSocket, both sides can send at any time.
Polling means asking again and again. It is simple and often good enough.
Several servers need a common channel, for example Redis with pub/sub.
Also check for open connections who may do what.

## cards
Q: What is the difference between HTTP and a WebSocket?
A: With HTTP, the client asks and the server answers. A WebSocket stays open, and both can send at any time.
Q: What is polling?
A: Asking the server again and again whether there is something new.
Q: Why does a chat with two servers need something like Redis?
A: Two people can be connected with different servers. Messages have to go from one server to the other.

## check
? A page shows the weather, which changes once an hour. What is sensible?
+ Ask again now and then | It is simple, and a delay of a few minutes bothers nobody.
- A WebSocket for each visitor | That works, but it is much effort for very little.
- Never ask again | Then the page shows yesterday's weather.
? Who can begin to talk on an open WebSocket?
+ Both sides at any time | That's the difference from normal requests.
- Only the browser, and the server answers | That is how HTTP works.
- Only the server | It is a connection in both directions.

# uploads
needs: api, validation

## start
When users send pictures or documents, the project receives something it can't look into easily: a **file**. It can be big, it can pretend to be something else, and it has to be kept somewhere.

Files usually don't belong in the database, and not on the disk of the web server either. There are special stores for them, called **object storage**, for example Amazon S3 or Cloudinary. The database only keeps the address of the file.

So the way is: the browser sends the file, the server checks size and type, gives it a new name, puts it into the store, and writes the address into the database.

## why
Servers are often replaced or started again, and then their disk is empty. If there are two servers, the picture is only on one of them. A store outside solves both, and it can deliver pictures quickly to the whole world.

The checks are necessary because an upload is an open door. Somebody can send a film of 50 gigabytes until the disk is full, or a program that calls itself `photo.jpg`.

## example
The post office weighs the parcel: that is the check of the size. It looks inside with X-rays instead of believing the label: that is the check of the type. It puts a new number on it, because "for Peter" exists twice. And it goes into the warehouse, not under the counter: that is the object storage.

You get a slip with the number. The slip is what the database keeps.

## inside
The end `.jpg` in the name says nothing, because everybody can rename a file. The header that names the type also comes from the sender. The first bytes of the content are more reliable: every kind of file has a typical beginning.

For big files, there is a trick: the server makes a **signed URL**, a kind of ticket that is valid for some minutes. With it, the browser sends the file directly to the store, and the server has no work with it.

Pictures should be made smaller afterwards. A photo from a phone has 5 megabytes, and a small picture in a list needs perhaps 50 kilobytes.

## fails
The upload breaks at 90%. The type isn't supported. The store is unreachable, but the entry in the database is already there, and it points to nothing. So first store the file, then write the entry. Files that nobody needs any more also stay forever, if nobody deletes them.

## simpler
Weigh it, look inside, give it a new name, put it into the warehouse, and only write down the shelf number.

## another
At a cloakroom, you hand over your coat and get a number. The coat hangs in the back, and you carry only the number. The cloakroom doesn't take pianos, and it doesn't believe you if you say that the piano is a coat.

## remember
Check the size and the real type on the server. Don't trust the file name.
Files go into an object storage, the database keeps only the address.
Give each file a new, random name.
With a signed URL, the browser can send big files directly to the store.

## cards
Q: Where should uploaded files be kept?
A: In an object storage such as S3 or Cloudinary. The database keeps only the address.
Q: Why isn't it enough to check the end of the file name?
A: Everybody can rename a file. The content has to be checked.
Q: What is a signed URL?
A: An address that is valid for a short time and allows exactly one upload or download.

## check
? Why shouldn't pictures lie on the disk of the web server?
+ They are gone when the server is replaced, and a second server doesn't have them | An outside store is there for all servers.
- Web servers have a disk, but it can only hold programs and no pictures at all | They do, but it isn't safe to rely on them.
- Pictures are forbidden on servers | They aren't, it is just unpractical.
? A user sends `holiday.jpg`, and it is really a program. What helps?
+ Looking at the content and giving the file a new name | The name is only what the sender claims.
- Only accepting files whose names end in `.jpg` or `.png` | The name proves nothing.
- Only allowing uploads at night | That changes nothing.
