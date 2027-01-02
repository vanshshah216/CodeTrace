# Express
needs: api, middleware

## start
Node.js can already answer requests by itself, but only in a very bare way: you get the address as text and have to take everything apart yourself. Express puts a thin layer on top. You say "when somebody asks for `GET /products`, run this function", and Express finds the right function for each request.

## example
Think of the reception desk in an office building. A visitor says where they want to go. The receptionist looks at the list, sends them through the security check, and then to the right room. Express is the reception desk. The rooms are your functions, and the security check is your middleware. What happens in the rooms isn't the receptionist's business.

## inside
Express keeps a list of everything you registered with `app.use`, `app.get` and so on, in exactly this order. A request walks through the list from top to bottom. Each entry whose address fits gets its turn. It can answer, or call `next()` to pass the request on. If nobody answers, Express sends a 404 by itself.

`express.json()` is such an entry too. It reads the body of the request and turns the JSON into `req.body`. If this line is missing or stands too far down, `req.body` is `undefined`. Nearly every beginner meets this problem once.

## fails
In version 4, an error in an `async` function isn't caught by Express: the visitor waits, and gets no answer. You need `try` and `catch`, or a small wrapper such as `asyncHandler`. Version 5 does this by itself. So look at the version in `package.json` before you answer a question about it.

## simpler
Express is a list: "for this address, run this function".

## another
Think of the menu when you phone a company: "Press 1 for orders, 2 for repairs". The menu solves no problem itself. It only connects you with the right person, and sometimes it asks for your customer number first. If no number fits, it says "This choice isn't possible".

## remember
Express finds the function that belongs to an address.
Everything runs in the order in which it was registered.
It decides very little for you: structure, checks and errors are your job.

## cards
Q: What does Express do?
A: It looks at the method and address of a request and runs the functions that you registered for them.
Q: Why can `req.body` be `undefined`?
A: `express.json()` is missing, or it is registered after the route.
Q: What is a drawback of Express?
A: It decides almost nothing: structure, checking input and handling errors are up to you.

## check
? A login check is registered *after* the routes with `app.use(protect)`. What happens?
+ The routes answer without a check | Express goes from top to bottom, and the route has already answered.
- The check runs first anyway, because it is a middleware | The order of registration decides.
- Express reports an error | It can't know what you meant.

# FastAPI
needs: api, types

## start
FastAPI is a tool for building APIs in Python. Its special idea: you write down which types a function expects, and FastAPI makes three things out of it. It checks the incoming data, turns it into the right type, and writes a documentation page that you can open under `/docs`.

## example
Imagine a clerk who reads the labels on the boxes of a form: "Number of children (whole number)". If somebody writes "two", the clerk gives the form back at once and says which box is wrong. You as the boss only get forms that are filled in properly. You didn't have to explain anything to the clerk, because the labels were enough.

## inside
When the server starts, FastAPI reads the types of all your functions. For each request, it compares address, body and headers with them. This is done by a library called Pydantic. If something doesn't fit, it answers with 422 and names the field, and your function isn't called at all.

`Depends(get_user)` means: call `get_user` first and give me its result. This is how logins and database connections usually come into the function.

A function with `async def` may use `await` and shares one worker with others. A normal `def` runs in a separate thread. If you do something slow in `async def` without `await`, the whole server stands still.

## simpler
You write what you expect. FastAPI refuses everything else and explains why.

## another
Think of a coin slot. It is cut so that only the right coins fit. A button or a foreign coin falls out again at once, and nobody inside the machine has to check anything. In FastAPI you cut the slot by writing down the types.

## remember
Types in the function are the check, the conversion and the documentation.
Wrong input gets a 422 before your code runs.
`Depends` brings in what a function needs, such as the user or the database.

## cards
Q: What does FastAPI do with the types of your parameters?
A: It checks and converts the input, and writes the documentation page.
Q: What does the status code 422 mean in FastAPI?
A: The input didn't fit the types. Your function wasn't called.
Q: What is `Depends` for?
A: FastAPI calls the given function first and passes on its result, for example the logged-in user.

## check
? A handler is `async def` and calls a slow normal function for 5 seconds. What happens?
+ The server can't answer anybody else during that time | Without `await`, the event loop stands still. Use a normal `def`, or a version with `await`.
- Only this one request is slow, and all the others are answered as usual | That would be the case with `await`.
- FastAPI stops the function | It doesn't watch the time.

# Flask
needs: api, decorators

## start
Flask is a small tool for websites and APIs in Python. With five lines, you have a running server. It connects addresses with functions, can fill HTML templates, and leaves the rest to you. That's why it calls itself a "micro" framework.

## example
Flask is an empty flat with water and electricity. You can move in today. But you have to bring the kitchen, the wardrobes and the lamps yourself, and you can choose them. Django would be the furnished flat: everything is there, but the sofa isn't always your taste.

## inside
`@app.route("/hello")` puts your function into a list, together with the address. When a request comes, Flask looks it up, calls the function, and makes an answer out of what it returns: a text becomes a page, and a dictionary becomes JSON.

`request` looks like a global variable, but it isn't one. For each request, Flask puts the right one in its place. That's why you get an error ("working outside of request context") if you use it somewhere else.

`render_template` fills an HTML file with values, using Jinja. Everything in `{{ }}` is escaped, which protects against XSS, unless somebody adds `|safe`.

## fails
The built-in server (`flask run`) is meant for development. With `debug=True`, somebody who causes an error can even run code on your server in some circumstances. On a real server, a program such as Gunicorn runs Flask, with debug switched off.

## simpler
Flask connects addresses with Python functions. You choose everything else yourself.

## another
Think of a small workshop with an empty table and three good tools. You can start within a minute. Everything else, such as shelves or a second lamp, you buy when you need it, and you choose it yourself.

## remember
`@app.route` connects an address with a function.
Small core, and everything else as extensions.
Never use `debug=True` on a real server.

## cards
Q: Why is Flask called a micro framework?
A: It only has the core: addresses, requests and templates. Database, login and forms are extensions.
Q: What does `@app.route("/hello")` do?
A: It tells Flask to call the function below when somebody opens `/hello`.
Q: Why must `debug=True` not run on a real server?
A: It shows inside information, and can allow strangers to run code.

## check
? A Flask function returns a dictionary. What does the browser get?
+ JSON | Flask turns it into JSON by itself.
- A Python object | It can't travel over the network like that.
- An empty page | Flask knows what to do with dictionaries.

# Django
needs: api, models

## start
Django is a complete tool set for websites in Python. Access to the database, user accounts, forms, an admin page and protection against common attacks are already in it. Its motto is that you shouldn't build the same thing again for every project.

## example
A furnished flat: bed, stove and washing machine are there. You can live in it at once. In return, the kitchen is where it is. Whoever wants to put it somewhere else has more work than with an empty flat.

## inside
A request goes through several stations. `urls.py` finds the function that belongs to the address, which is called a **view**. The view asks the **models**, which describe the tables. And the **template** makes the HTML. This is similar to the well-known MVC pattern, but in Django the view is what others call the controller. That confuses many people in interviews.

If you change a model, `makemigrations` writes a script with the difference, and `migrate` carries it out. Both belong in Git, so that every copy of the project takes the same steps.

Queries are lazy: `Order.objects.filter(...)` doesn't ask the database yet. It only does so when you go through the result. This is convenient, and the reason for many N+1 problems. `select_related` and `prefetch_related` load what belongs to it beforehand.

## simpler
Django is a construction kit for websites in which almost everything is already there.

## another
Think of a package holiday. Flight, hotel and breakfast are arranged and fit together. That is quick and comfortable. But if you want to sleep in another town on the third day, it gets complicated.

## remember
Much is included: accounts, admin page, forms, database access.
Way of a request: `urls.py`, view, model, template.
`makemigrations` writes the change, `migrate` carries it out.

## cards
Q: What do `makemigrations` and `migrate` do?
A: The first writes a script with the change of the models. The second carries it out in the database.
Q: What is a view in Django?
A: The function or class that answers a request. Elsewhere it is called a controller.
Q: What are `select_related` and `prefetch_related` for?
A: They load connected entries together, and so avoid the N+1 problem.

## check
? For which project does Django fit best?
+ A website with accounts, forms and an admin page | Exactly these things are already in it.
- One single small function as an API | Then most of Django would stay unused.
- An app that runs only in the browser and has no server at all | Django runs on the server.

# Spring
needs: api, classes, dependencies

## start
Spring is the most widespread tool set for servers in Java. With Spring Boot, a project starts with few settings. You write classes and put annotations above them, and Spring creates the objects, connects them, and calls them when requests come in.

## example
Think of the director of a theatre. You write on each actor's slip which role they play and what they need. The director reads all slips before the play, gives everybody their props, and calls them on stage at the right moment. The actors don't fetch anything themselves.

## inside
When it starts, Spring searches your classes for marks such as `@RestController`, `@Service` and `@Repository`. From each it makes one object, a **bean**, and keeps it in the container. If the constructor of a class says that it needs an `OrderService`, Spring hands it over. That is dependency injection.

`@GetMapping("/orders")` connects an address with a method. What the method returns is turned into JSON.

`@Transactional` works with a wrapper: Spring puts a second object in front of yours, which begins the transaction, calls your method, and ends it. That's why it doesn't work when a method of the *same* class calls it: that call doesn't go through the wrapper. This is one of the favourite questions about Spring.

## simpler
You write what each class is, and Spring puts everything together.

## another
Think of a large hotel. You don't look for a cleaner yourself. You write "please clean" on a card, and the house sends the right person. In Spring you write down what a class needs, and the framework brings it.

## remember
Spring creates the objects (beans) and connects them.
Annotations say what something is: `@RestController`, `@Service`, `@Repository`.
`@Transactional` only works for calls that come from outside of the class.

## cards
Q: What is a bean in Spring?
A: An object that Spring creates, keeps, and hands to others.
Q: When does `@Transactional` have no effect?
A: When the method is called from within the same class, because the call doesn't go through Spring's wrapper.
Q: What is the difference between Spring and Spring Boot?
A: Spring Boot is Spring with sensible defaults and a built-in server, so a project starts with few settings.

## check
? Who creates the `OrderService` that a controller needs in its constructor?
+ Spring, when it starts | It finds the class by its annotation and hands it over.
- The controller with `new` | That's what dependency injection avoids.
- The browser | It knows nothing about classes on the server.

# Next.js
needs: components, rendering

## start
React only takes care of the user interface. For a real website, you also need addresses, a server and fast loading. Next.js brings that along. You put a file into a folder, and it becomes a page. Parts of the page are made on the server, and parts in the browser.

## example
A restaurant that cooks in the kitchen and at the table. The main course comes ready from the kitchen (the server). But the pancake is flamed at the table, because you want to take part (the browser). Next.js decides with one line which dish is prepared where.

## inside
In the `app` folder, the folders are the addresses: `app/products/[id]/page.tsx` is the page for `/products/7`. A `layout.tsx` is the frame around it, and `loading.tsx` is shown while something is still loading. A `route.ts` answers like an API.

Every component is a **server component** at first. It runs only on the server, may ask the database directly, and its code never gets to the browser. If the file begins with `"use client"`, it also runs in the browser and may use state and clicks.

The danger lies at the border: what a server component gives to a client component travels to the browser and can be read there. If you pass on the whole user, the hash of the password goes along.

There is also a cache on several levels. "I changed something, and the old version is still there" has its reason there most of the time.

## simpler
Next.js is React with a server, and with folders that become pages.

## another
Think of a furniture shop. Some pieces stand there ready built, and you can take them home at once. Others come in a box, and you put them together at home, because they have to fit your room. Next.js decides for each part which of the two is better.

## remember
Folders are addresses, and `page.tsx` is the page.
Server components are the default. `"use client"` is for state and clicks.
What goes from the server to a client component can be seen in the browser.

## cards
Q: What does Next.js add to React?
A: Pages from folders, rendering on the server, API routes and caching.
Q: What can a server component do that a client component can't?
A: Ask the database directly and use secrets, because its code never reaches the browser.
Q: Which file becomes the page `/about` in the `app` folder?
A: `app/about/page.tsx`.

## check
? A server component hands `user` with all fields to a client component. What is the risk?
+ All fields travel to the browser, even secret ones | Pass on only what is shown.
- The page can't be drawn, because client components take no objects | It works, and that's why nobody notices it.
- The user is deleted | Reading changes nothing.

# React
needs: components, state

## start
React is a library for user interfaces. You describe how the page should look for a certain state of the data. If the data changes, React takes care that the page follows. You never say "delete the third line", you say "this is the list".

## example
You order a cake at a baker's: "chocolate, with 20 candles". You don't tell him how to knead. If you change your order to 21 candles, he adds one, and doesn't bake a new cake. You describe the goal, and he finds the shortest way. This is called *declarative*.

## inside
Your components give back a description of the page: normal objects in the memory, known as the virtual DOM. When something changes, React calls the component again, compares the new description with the old one, and changes only the differences in the real page. This comparison is called reconciliation.

When a component is drawn again, all components inside it are normally drawn again too, even if their props are the same. Usually that is no problem, because the comparison is quick. If a part is really slow, `memo` can skip it.

Hooks such as `useState` and `useEffect` must always be called in the same order. React doesn't know their names, only "the first, the second, the third". That's why they mustn't stand in an `if` or in a loop.

## simpler
You say how it should look. React makes the page look like that.

## another
Think of a spreadsheet. You change one number, and every cell that depends on it changes by itself. You never repaint a cell. In React you change the data, and the page follows.

## remember
The page is a function of the data: same data, same page.
React compares old and new, and changes only the differences.
Hooks always at the top, never in an `if` or a loop.

## cards
Q: What is the virtual DOM?
A: A description of the page in the memory. React compares the old one with the new one and only changes the differences in the real page.
Q: When is a component drawn again?
A: When its state changes, when the component around it is drawn again, or when a context it uses changes.
Q: Why mustn't hooks stand in an `if`?
A: React recognises them only by their order. If one is left out, all the following ones are mixed up.

## check
? What does "declarative" mean with React?
+ You describe how the page should look, not each single step | React finds the way there.
- You have to declare every variable before a component may use it | That has nothing to do with it.
- The page never changes | It changes with the data.

# Redux
needs: shared-state

## start
Redux is a store for data that many parts of a page need. It has strict rules: there is one place for the data, nobody changes it directly, and every change is described by a message.

## example
The accounts of a club. Nobody simply takes money out of the box. Whoever wants something hands in a slip: "50 euros for paint" (the action). The treasurer enters it according to fixed rules (the reducer). At the end, the book shows exactly why the box holds as much as it does.

## inside
A component calls `dispatch({ type: "cart/added", payload: product })`. The store gives the old state and this message to the reducer. The reducer calculates the new state from them, without changing the old one, and without doing anything else. Then all components that chose this part with `useSelector` are drawn again.

With Redux Toolkit, you write much less. `createSlice` makes actions and reducers in one go. There, it even looks as if you change the state directly (`state.items.push(...)`), but a library called Immer makes a clean copy in the background.

A reducer must not send requests. That happens in thunks or with RTK Query.

## simpler
One box for shared data, and a slip for each change.

## another
Think of the noticeboard in a shared flat. Everybody reads the same board. Nobody rubs something out secretly: you write a note such as "milk is empty", and one person updates the board by clear rules. So you can always find out who changed what.

## remember
Action: what happened. Reducer: how the new state is made from it.
The state is never changed directly.
It is worth it for much shared data. For little, it is too much.

## cards
Q: What is the way of a change in Redux?
A: Component → dispatch an action → reducer calculates the new state → components are drawn again.
Q: Why must a reducer not send requests?
A: It has to give the same result for the same input each time, so that changes can be followed and repeated.
Q: What does Redux Toolkit make easier?
A: Less code: `createSlice` makes actions and reducers together.

## check
? Only one form needs the text in its field. Does it belong in Redux?
+ No, local state is enough | Nobody else needs it.
- Yes, all data belongs in Redux | Only what several parts share.
- Yes, otherwise it is lost while typing | Normal state keeps it too.

# Zustand
needs: shared-state

## start
Zustand is a very small store for shared data in React. You make a hook with `create`, and every component can take from it what it needs. There are no slips, no treasurer and no wrapper around the app.

## example
A shared shopping list on the fridge. Everybody can read it and write on it. That's quick and enough for a family. For a company with 200 people, you would soon wish for rules, and you would arrive at something like Redux.

## inside
The store lives outside of React. Components register with the part that interests them: `useCart((state) => state.count)`. After each change, Zustand compares only this part. If it is the same as before, the component isn't drawn again. If you take the whole store with `useCart()`, the component is drawn again after *every* change.

`set((state) => ({ count: state.count + 1 }))` merges the new values into the old ones. With the `persist` addition, it stores the data in the browser, so that it is still there after a reload.

## simpler
A shared notepad for all components.

## another
Think of a small radio in the kitchen. Everybody in the room hears the same programme, and anybody can turn the knob. Nobody needs a studio for that.

## remember
A hook reads from the store, `set` changes it.
Choose only the part that you need, so that less is drawn.
Without `persist`, everything is gone after a reload.

## cards
Q: How is Zustand different from Redux?
A: Far less code and fewer rules: no actions, no reducers, no wrapper.
Q: Why should a component choose only a part of the store?
A: It is then only drawn again when this part changes.
Q: What does `persist` do?
A: It saves the store in the browser, so that the data survives a reload.

## check
? `const store = useCart()` in a small button. What is the drawback?
+ The button is drawn again after every change in the store | With `useCart((s) => s.count)`, it only reacts to `count`.
- It doesn't work, because only pages are allowed to read a store | It works, but draws too often.
- The store is deleted | Reading deletes nothing.

# MongoDB with Mongoose
needs: database, models

## start
MongoDB is a database that stores documents, which look like JSON. Each document in a collection could look different. Mongoose is a library for Node.js that brings order into it: you describe in a schema which fields there are, and Mongoose checks this before saving.

## example
MongoDB is a cupboard with drawers into which you can put any piece of paper. Mongoose is the assistant in front of it, who looks at each sheet: "The price is missing, please fill it in." But if somebody goes to the cupboard without the assistant, for example another program, they can still put in what they like.

## inside
`mongoose.model("Order", schema)` connects a schema with a collection (called `orders`). `Order.find({ user: id })` becomes a question to MongoDB, and the results come back as objects with methods such as `save()`.

`ref: "User"` in a schema is only a remark. MongoDB doesn't check whether this user exists. `populate("user")` fetches the user with a second query and puts it in the place of the number.

There are steps before and after saving, called hooks: `pre("save", ...)`. That's where passwords are often hashed. The code has to ask `isModified("password")`, otherwise the hash is hashed again with each change of the profile, and nobody can log in any more.

`findOneAndUpdate` doesn't call these hooks, and by default it doesn't check the rules of the schema either. `lean()` gives you simple objects without all the methods, which is quicker for pure reading.

## simpler
MongoDB keeps flexible documents, and Mongoose makes sure that they have the right form.

## another
Think of a photo club where people may send in pictures of any kind. Before a picture goes onto the wall, somebody checks the rules: title there, date there, right size. The wall is MongoDB, and would take anything. The person with the rules is Mongoose.

## remember
The schema is checked in your code, not in the database.
`ref` is only a remark, `populate` fetches the rest with another query.
Hooks such as `pre("save")` don't run with every way of changing data.

## cards
Q: What does Mongoose add to MongoDB?
A: Schemas with rules, models, and helpers such as `populate` and hooks.
Q: Does MongoDB check that a `ref` points to something that exists?
A: No. It is only a remark for Mongoose.
Q: Why does a `pre("save")` hook for passwords check `isModified`?
A: Otherwise the hash would be hashed again with every change of the user.

## check
? What does `populate("user")` do with a list of orders?
+ It fetches the users in an additional query and puts them in | For the whole list, it needs one more query, not one per order.
- It creates a new user for each order that doesn't have one yet | It only reads.
- It deletes orders without a user | It only leaves the field empty for them.

# MongoDB
needs: database, models

## start
MongoDB stores documents instead of rows. A document looks like JSON and can hold lists and further objects inside. Documents that belong together lie in a collection. You don't need to decide beforehand which fields there will be.

## example
A folder with one sheet per customer. On Ada's sheet, there are three phone numbers, and on Bo's there is none. Everything about Ada stands on one sheet, so you only pull out one. In a relational database, the phone numbers would lie in another drawer.

## inside
Documents are stored in a compact form called BSON, which also knows dates and exact numbers. Each document has an `_id`, which is unique and has an index automatically.

A change to one document is always complete or doesn't happen. For several documents, you need a transaction, and that requires a replica set. That's why it often helps to put things that belong together into one document. The limit is 16 megabytes for each.

Questions are written as objects: `{ price: { $lt: 50 } }`. For calculations, there is the aggregation pipeline: steps such as filter, group and sort, one after the other.

## fails
Freedom has a price: if one part of the code writes `userId` and another one `user_id`, MongoDB accepts both. So the rules have to stand somewhere, in the code or in a check of the collection. If an unchecked object from a request is used as a condition, somebody can send `{ "$ne": null }` and match everything.

## simpler
Everything about one thing lies in one document that can have any form.

## another
Think of recipe cards. Everything about one dish is on its card: ingredients, steps, a photo. One grip, and you can cook. But if you want to know in which dishes there is garlic, you have to go through all the cards, unless you have made a list for it.

## remember
Documents in collections instead of rows in tables.
One document changes completely or not at all.
Flexible, so somebody else has to look after the form: your code.

## cards
Q: What is a document in MongoDB?
A: An entry that looks like JSON and can hold lists and objects inside.
Q: What is guaranteed when you change a single document?
A: The change happens completely or not at all.
Q: When is a relational database the better choice?
A: When many things are connected with each other, and the database itself should watch over it.

## check
? A blog stores all comments *inside* the article. What becomes a problem with a famous article?
+ The document gets bigger and bigger, and may have at most 16 MB | Things that grow without a limit belong in their own collection.
- Comments can't be stored in lists, so each one needs an article of its own | They can, as long as there are few.
- MongoDB deletes old comments | It deletes nothing by itself.

# PostgreSQL
needs: database, relations

## start
PostgreSQL is a relational database: tables with fixed columns that point to each other. It is free, more than 25 years old, and known for keeping its promises. You ask it in SQL.

## example
A very exact accountant. She doesn't accept a slip on which a field is missing. She doesn't accept an invoice for a customer who doesn't exist. This is sometimes annoying. But after ten years, the books are still right.

## inside
Rules stand directly in the tables: `NOT NULL` (must not be empty), `UNIQUE` (only once), `REFERENCES` (must exist over there), `CHECK` (for example `price >= 0`). They hold for every program that writes.

When you change a row, PostgreSQL doesn't overwrite the old one. It writes a new version next to it. So somebody who is just reading can go on seeing the old state, and readers don't block writers. This method is called MVCC. Old versions are tidied up later by a process called vacuum.

Before each query, a planner thinks about the best way. `EXPLAIN ANALYZE` shows you what it chose and how long it took.

Each connection is a process of its own and needs several megabytes. A few hundred at the same time are already many. That's why a pooler stands in front of it in serverless projects.

And if you want flexibility, there is `JSONB`: a column that holds JSON and can be searched.

## simpler
Tables with strict rules that the database itself enforces.

## another
Think of a railway with signals and switches. A train can't drive into a track that is taken, and a journey is either completely planned or not at all. The rules cost a little time. In return, nothing crashes when many trains are on the way.

## remember
Rules such as `UNIQUE` and `REFERENCES` always hold, for every program.
Transactions: all or nothing.
Connections are expensive, so they are shared in a pool.

## cards
Q: What makes PostgreSQL different from MongoDB?
A: Fixed tables, relations that the database watches over itself, and SQL. MongoDB stores flexible documents.
Q: What does `REFERENCES users(id)` do?
A: The database only accepts entries whose user really exists.
Q: What does `EXPLAIN` show?
A: How the database carries out a query, for example whether it uses an index.

## check
? Your code has a bug and wants to save an order for a user who doesn't exist. What does PostgreSQL do with a foreign key?
+ It refuses the entry | The rule stands in the database, so it holds even if the code is wrong.
- It creates the user | It doesn't invent data.
- It saves the order with an empty user | Only if the column allowed that and the code sent it that way.

# MySQL
needs: database, relations

## start
MySQL is a relational database, like PostgreSQL. It has been part of websites since the nineties, and almost every host offers it. You ask it in SQL, with a few small differences.

## example
The post office on the corner: it is everywhere, everybody knows how it works, and it does the usual things quickly. For very special parcels, you might go somewhere else.

## inside
MySQL stores a table sorted by its primary key. The row itself lies in the index of the key. So reading by `id` is particularly quick, and all other indexes only note the `id` and then have to look a second time. A short primary key therefore pays off, because it stands in every index.

Transactions and foreign keys need the storage engine InnoDB, which has been the default for a long time.

One well-known trap: the old character set `utf8` can't store all characters, for example no emoji. `utf8mb4` is the right one.

## simpler
A widespread database with tables, quick for everyday things.

## another
Think of a well-kept warehouse list with one line for each item. Ask "which red shoes in size 40 are left?", and the answer comes at once, because the list is sorted by exactly these columns.

## remember
Relational, SQL, offered nearly everywhere.
The table is sorted by the primary key.
Use `utf8mb4`, otherwise emoji cause errors.

## cards
Q: What is special about the primary key in MySQL?
A: The table is stored in its order, so reading by it is particularly fast.
Q: Why `utf8mb4` and not `utf8`?
A: The old `utf8` can't store all characters, such as emoji.
Q: How do you prevent SQL injection with MySQL?
A: With placeholders: `query("... WHERE id = ?", [id])`, never by putting texts together.

## check
? Why is a very long text a bad primary key in MySQL?
+ It stands in every other index too, which makes them all bigger | The other indexes note the primary key.
- MySQL allows only numbers there, and has to turn each text into a number first | Texts are allowed.
- It can't be unique | It can, it just costs space.

# SQLite
needs: database

## start
SQLite is a complete SQL database that consists of one file. There is no server, no password, and nothing to install. Your program opens the file directly. It is on every smartphone, and probably the most widespread database in the world.

## example
A notebook in your bag instead of an archive with staff. You have it with you at once, and it costs nothing. But only one person can write in it at a time, and if two offices need it, it can lie only on one desk.

## inside
Other databases are programs of their own that you talk to over a connection. SQLite is a library that runs *inside* your program. That's why reading is extremely fast: nothing travels.

While somebody writes, others who want to write have to wait. With WAL mode (`PRAGMA journal_mode=WAL`), at least reading goes on during that time. For a website with moderately many visitors, this is often enough.

On servers that are replaced with every release, the file is gone afterwards, because it lies on the disk of this server. This is the most common surprise when a student project goes online.

SQLite is relaxed about types: a text fits into a number column, if you don't create the table with `STRICT`. And foreign keys only count when they are switched on for the connection.

## simpler
A whole database in a single file.

## another
Think of a bicycle. No station, no timetable, no driver. You sit down and go. For one person in the city nothing is better. But you can't transport a school class with it.

## remember
One file, no server, perfect for beginning, for tests and for apps.
Only one can write at a time.
The file must lie in a place that survives a new release.

## cards
Q: What makes SQLite different from PostgreSQL?
A: It is a library with one file inside your program, not a separate server.
Q: When does a project outgrow SQLite?
A: When many write at the same time, or when several servers need the same data.
Q: Why can the data be gone after a release?
A: The file lies on the disk of the server, and many hosts give you a fresh one each time.

## check
? Which project fits SQLite well?
+ An app that stores data on one device | One program, one file, no server.
- A shop with ten servers | They can't share the file well.
- A chat with thousands of messages per second | Too many write at the same time.

# SQLAlchemy
needs: orm

## start
SQLAlchemy is the usual way to work with SQL databases from Python. You describe tables as classes, and work with objects. Whoever wants to can also write queries that are close to SQL.

## example
A good secretary. You change things on your desk, and she notes what is new. Only when you say "done" (`commit`) does she carry everything to the archive in one go. If something goes wrong, she puts everything back (`rollback`).

## inside
The **session** is this secretary. It knows all the objects you loaded, remembers changes, and sends them together. Within a session, there is only one object for each row: if you load user 7 twice, you get the same one.

Connected things such as `order.user` are loaded only when you touch them. In a loop, that's the N+1 problem. `selectinload` and `joinedload` fetch them beforehand. If the session is already closed, touching them gives the error "DetachedInstanceError".

Each request should get its own session and close it at the end. A session that several requests share leads to very strange mistakes.

The library has two levels: Core, which is close to SQL, and the ORM on top.

## simpler
You work with Python objects, and SQLAlchemy writes the SQL.

## another
Think of an interpreter on a journey. You speak your own language, they order in the local one, and bring you the answer in yours. But it helps to know a few words yourself, so that you notice when they make a long detour.

## remember
The session collects changes, `commit` writes them.
Connected data is loaded late, so watch out in loops.
One session per request, and close it.

## cards
Q: What is a session in SQLAlchemy?
A: It holds the loaded objects, remembers changes, and writes them together with `commit`.
Q: What does `selectinload` do?
A: It loads connected entries for the whole list with one more query, instead of one per entry.
Q: What happens without `commit()`?
A: The changes are thrown away when the session is closed.

## check
? You add an object with `session.add(user)`, and the program ends. Nothing is in the database. Why?
+ `session.commit()` is missing | Until then, the changes are only in the session.
- `add` works only for lists | It is right for one object.
- SQLite was used | It works with SQLite as well.

# Prisma
needs: orm, types

## start
Prisma connects TypeScript projects with a database. You write in one file, `schema.prisma`, which tables there are. From it, Prisma makes a client that knows all fields. If you mistype a name, your editor underlines it in red.

## example
You give an architect one drawing. From it, they build the house (the tables), and give you a set of keys on which it says exactly which door each one opens (the client with types). If you change the drawing, you need new keys. That's `prisma generate`.

## inside
`prisma migrate dev` compares the schema with the database, writes an SQL file with the difference, and carries it out. These files belong in Git. `prisma db push` does the same without a file, which is fine for trying things out, but not for a real database.

`include: { user: true }` loads connected data. Prisma never loads it secretly, so an N+1 problem only arises if you write a query in a loop yourself.

In serverless projects, each function opens its own connections, and quickly there are too many. A pooler in front of the database helps. While developing, Next.js reloads the code all the time, and that's why many projects have a file that keeps one single `PrismaClient`.

## simpler
One file describes the data, and Prisma makes everything else from it.

## another
Think of a map app that knows the whole city. You type a street, and it suggests the right ones and marks the wrong ones in red. You notice a mistake while you are typing, and not when you are standing in front of a river.

## remember
`schema.prisma` is the single source for tables and types.
After each change: a migration and `prisma generate`.
In serverless projects, watch the number of connections.

## cards
Q: What is made from `schema.prisma`?
A: The migrations for the database and a client with exact types.
Q: What is the difference between `migrate dev` and `db push`?
A: `migrate dev` writes a file with the change that can be repeated. `db push` changes the database directly, without a history.
Q: Why do many Next.js projects keep one single `PrismaClient`?
A: Otherwise each reload while developing opens new connections, until there are none left.

## check
? You add a field to `schema.prisma`, but the editor doesn't know it. What is missing?
+ `prisma generate` | The client is only made anew with this command.
- A new database | The field must be added by a migration, but the client is another step.
- Restarting the computer | The command is enough.

# Sequelize
needs: orm

## start
Sequelize is an ORM for Node.js that has been around for a long time. You describe tables as models in JavaScript and work with methods such as `findAll`, `create` and `update`. It works with PostgreSQL, MySQL, SQLite and others.

## example
A universal remote control for different televisions. The buttons are always the same, no matter which device is behind it. For the special functions of one device, you sometimes need its own remote control after all, which here is SQL.

## inside
Relations are described with sentences: `User.hasMany(Order)` and `Order.belongsTo(User)`. Both sides are needed if you want to load in both directions. `include: User` fetches what belongs to it with a join.

`sequelize.sync()` creates missing tables. With `{ force: true }`, it deletes them first, *with all the data*. This is convenient on the first day and a disaster on a real server. Migrations are the safe way.

## simpler
JavaScript objects in the code, tables in the database, and Sequelize in between.

## another
Think of ordering with pictures in a restaurant abroad. You point, and the right dish comes, without one word of the foreign language. For a special wish, you need the words after all.

## remember
`hasMany` and `belongsTo` describe relations.
`include` loads what belongs to it at once.
Never use `sync({ force: true })` on a real database.

## cards
Q: What does `sync({ force: true })` do?
A: It deletes the tables and creates them anew. All data is gone.
Q: How do you load orders together with their users?
A: With `include: User` in `findAll`.
Q: Why are migrations better than `sync()`?
A: Every change is a file that can be checked and repeated, and existing data stays.

## check
? Where does the foreign key stand with `User.hasMany(Order)`?
+ In the orders | Each order belongs to one user. It stands on the side of the many.
- In the users | One field can't hold many orders.
- In a third table | That is needed for many to many.

# Spring Data
needs: orm, dependencies

## start
With Spring Data, you write only an interface, and Spring makes the access to the database from it. From the method name `findByEmail`, it can tell which query is needed. You never write the code for it.

## example
A very good waiter who understands from the name of a dish what you want. "Soup without onions, large" is enough. But if the order gets longer than the menu, it is better to write it down, and that's what `@Query` is for.

## inside
When it starts, Spring reads the names of the methods and takes them apart: `find`, `By`, `Email`, `And`, `Active`. It makes a query out of them and an object that carries it out. If a field in the name doesn't exist, the program doesn't even start. That's good, because you notice it at once.

Below it is JPA, usually with Hibernate. An entity that was loaded in a transaction is watched. If you change a field, it is saved at the end, even without `save()`. That surprises many people.

Relations are `LAZY` or `EAGER`. Lazy ones are loaded when you touch them, and if the transaction is already over, you get the "LazyInitializationException". `JOIN FETCH` or `@EntityGraph` loads them at once.

## simpler
You name the method, and Spring writes the query.

## another
Think of a form for orders in a warehouse. You only write the heading, "find by name", and the warehouse knows what to do. For unusual wishes you still write a letter yourself.

## remember
An interface is enough, and the method name becomes the query.
For complicated questions there is `@Query`.
Changes to loaded entities are saved at the end of the transaction.

## cards
Q: How does `findByEmail` work without your code?
A: Spring takes the name apart when it starts, and makes a query for the field `email` from it.
Q: What causes a `LazyInitializationException`?
A: Connected data is touched after the transaction has already ended.
Q: How do you avoid N+1 with JPA?
A: With `JOIN FETCH` or `@EntityGraph`, which load what belongs to it in one query.

## check
? You write `findByEmial` by mistake. When do you notice it?
+ When the program starts | Spring finds no field with this name and stops.
- When the first visitor comes | The names are already checked at the start.
- Never | It would be impossible to make a query from it.

# Supabase
needs: database, row-rules

## start
Supabase gives you a finished backend: a PostgreSQL database, user accounts, a place for files, and an API that is made from your tables automatically. The browser can use it directly. So many projects don't need a server of their own at all.

## example
A shop in a shopping centre. Walls, electricity, security and a car park are already there. You only bring your goods. In return, you live with the rules of the house, and you have to lock your own cupboards.

## inside
Every table gets addresses of its own. `supabase.from("orders").select()` in the browser becomes a normal HTTP request to Supabase, and from there a query to PostgreSQL.

With the request goes the token of the logged-in person. In the database, `auth.uid()` gives their number, and the policies of row level security decide which rows they get. This is the only guard. If it is switched off for a table, everybody can read it.

There are two keys. The **anon key** may be in the browser. The **service role key** ignores all rules and may only be on a server.

If you need secret logic, for example a payment, there are functions on the server (Edge Functions) or your own backend.

## simpler
A rented backend. You only have to say who may see which row.

## another
Think of a serviced office. Reception, post room and archive are already there, and you rent them. You only furnish your own room. But you have to tell the guard exactly who may open which cabinet, because the archive has a door to the street.

## remember
Database, login, files and API from one provider.
Row level security is the only protection if the browser asks directly.
The service role key never belongs in the browser.

## cards
Q: What does Supabase offer?
A: A hosted PostgreSQL with accounts, file storage and an automatic API.
Q: What protects your data when the browser asks Supabase directly?
A: Row level security: policies in the database.
Q: Which key may be visible in the browser?
A: The anon key. The service role key never.

## check
? A new table was created, and RLS is off. Who can read it?
+ Every visitor | With the anon key from the page, anybody can ask for it.
- Only you, as the owner | The key stands in the page for all to see.
- Nobody | That would be so with RLS switched on and without a policy.

# JSON Web Tokens
needs: login

## start
A JSON Web Token, short JWT, is a signed note: "This is user 7, valid until 6 o'clock." The server issues it at the login. The browser shows it with each request, and the server only checks the signature.

## example
A concert ticket with a hologram. At the entrance, nobody calls the box office. They look at the hologram, and that's enough. Everybody can read what is on the ticket, but nobody can make one. And if you lose it, whoever finds it can get in.

## inside
It has three parts, separated by dots: header, content, signature. The first two are only written in another way (Base64), not encrypted. Paste one into a decoder and you can read it.

`jwt.sign({ id }, secret, { expiresIn: "1h" })` makes one, and `jwt.verify(token, secret)` checks it. `jwt.decode` only reads it, *without checking*. Confusing the two is a serious security hole.

The secret must be long and random, and stay out of the code. Whoever knows it can make themselves an administrator.

A short validity with a second, longer-lasting refresh token is the usual answer to the problem that a token can't be called back.

## simpler
A signed pass. Everybody can read it, and nobody can fake it.

## another
Think of a letter with a wax seal. Anybody can read the letter. But nobody can change a word without breaking the seal, and nobody else has the stamp. So whoever receives it can trust it, without asking the sender.

## remember
Signed, not encrypted: nothing secret belongs in it.
Always use `verify`, never only `decode`.
It stays valid until it runs out, also after logging out.

## cards
Q: What are the three parts of a JWT?
A: Header, content (payload) and signature.
Q: What is the difference between `verify` and `decode`?
A: `verify` checks the signature. `decode` only reads the content and believes everything.
Q: What is a refresh token for?
A: The normal token is only valid for a short time. With the refresh token, the browser gets a new one without a new login.

## check
? Is it all right to put a phone number into a JWT?
+ Better not, because everybody who has the token can read it | It is signed, but not encrypted.
- Yes, because the content of a token is encrypted with your secret | It isn't. It only looks like that.
- Yes, the signature hides it | The signature only prevents changes.

# server sessions
needs: login

## start
With sessions, the server remembers who is logged in. The browser only gets a random number in a cookie. With each request, the server looks up in its list who belongs to this number.

## example
The cloakroom at the theatre. You only get a number, and nothing about your coat stands on it. The coat hangs in the back. If the cloakroom loses its list, all the numbers are worthless. And if somebody misbehaves, their number can be crossed out at once.

## inside
In Express, `express-session` does the work. Without another setting, it keeps the list in the memory. This is only meant for development: it is gone after a restart, and with two servers, each has its own. For real use, it belongs in Redis or the database.

The cookie should have three settings. `httpOnly`: scripts can't read it. `secure`: only over HTTPS. `sameSite`: not with requests from foreign pages, which protects against CSRF.

After the login, the number should be made anew (`regenerate`), so that nobody can foist a number they know on somebody else beforehand.

## simpler
The browser has a number, and the server has the list.

## another
Think of the table number in a café. You only say "table 7", and the staff look up what table 7 has ordered. The number itself is worth nothing. When the bill is paid, they cross it out, and table 7 is free again.

## remember
Logging out works at once: remove the entry from the list.
The list belongs in a common store, not in the memory.
Cookie with `httpOnly`, `secure` and `sameSite`.

## cards
Q: What does the browser store with a session?
A: Only a random number in a cookie. Everything else is on the server.
Q: What is the advantage over a JWT?
A: The server can end a session immediately.
Q: Why isn't the memory of the server enough for the list?
A: It is empty after a restart, and a second server doesn't know it.

## check
? After each restart of the server, everybody is logged out. Why?
+ The sessions were only in the memory | Put them into Redis or the database.
- The browsers delete their cookies as soon as the server restarts | They are still in the browser, but the server no longer knows the number.
- The passwords have changed | They are still the same.

# Flask-Login
needs: login

## start
Flask-Login takes over the part *after* the check of the password: it remembers who is logged in, gives you `current_user`, and protects pages with `@login_required`.

## example
The porter in a club. You show your card at the entrance, and he remembers your face. When you walk through a door later, he nods. But he doesn't check whether the card is genuine. That was somebody else's job, and he doesn't know which rooms you may enter either.

## inside
`login_user(user)` writes the `id` into Flask's session, which is a signed cookie. With the next request, Flask-Login takes the `id` from it and calls your function with `@login_manager.user_loader`, which loads the user from the database. The result is `current_user`.

`@login_required` must stand *below* `@app.route`. If it is the other way round, Flask registers the unprotected function, and the page is open to everybody.

## simpler
It remembers who has logged in, and stops all the others.

## another
Think of a name badge at a conference. You show your papers once, at the beginning, and get the badge. After that, everybody knows who you are, until you give it back.

## remember
It remembers the login. Checking the password is your job.
`@login_required` belongs directly above the function, below `@app.route`.
It knows who you are, not what you may do.

## cards
Q: What does Flask-Login not do?
A: It doesn't check passwords and doesn't know about roles or permissions.
Q: What is the `user_loader` for?
A: It loads the user from the database with the `id` from the session, for each request.
Q: In which order do `@app.route` and `@login_required` stand?
A: `@app.route` at the top, `@login_required` below it.

## check
? A page with `@login_required` shows the order of another user. Why?
+ It only checks that somebody is logged in | Whether the order belongs to them has to be checked by your code.
- The cookie is broken, and belongs to somebody else now | Then you would land at the login page.
- Flask-Login shows all orders | It doesn't know any orders.

# bcrypt
needs: passwords

## start
bcrypt turns a password into a line that nobody can turn back. It adds a random part by itself, and it is slow on purpose. So even a thief with the whole database needs years for good passwords.

## example
A safe whose lock needs half a second for each try. If you know the number, you don't notice. If you want to try a million numbers, you stand there for six days. A quick lock would be open after a minute.

## inside
`bcrypt.hash(password, 10)` gives something like `$2b$10$N9qo8uLO...`. In it stand the version, the cost (10), the salt and the result. So you store only this one line.

The cost is a power of two: 10 means 1,024 rounds, 11 twice as many. Today, 10 to 12 are usual.

`bcrypt.compare(typed, stored)` reads the salt from the stored line, calculates again and compares. You must not hash yourself and compare with `===`: because of the new salt, the result would be different each time.

bcrypt only looks at the first 72 bytes. For very long passwords, this matters. And use the asynchronous version on a server, because the calculation would otherwise hold up everybody.

## simpler
It makes mince from a password, slowly, and with a different spice each time.

## another
Think of making a smoothie. From the same fruit you always get the same smoothie, but nobody can turn it back into fruit. bcrypt also works slowly on purpose. So somebody who wants to try a million recipes needs years.

## remember
Hash with `hash`, check with `compare`, never with `===`.
The salt stands in the result, and you don't have to store it separately.
The cost decides how slow it is: 10 to 12.

## cards
Q: What does the 10 in `bcrypt.hash(password, 10)` mean?
A: The cost. Each step up doubles the time.
Q: Why does the same password give a different hash each time?
A: Because bcrypt uses a new random salt each time.
Q: How do you check a password with bcrypt?
A: With `bcrypt.compare(typed, stored)`.

## check
? Somebody writes `if (await bcrypt.hash(typed, 10) === user.password)`. What happens?
+ Nobody can ever log in | The new salt gives another result each time. `compare` is right.
- It works, but slowly | It never gives the same line.
- Everybody can log in | The comparison is always false, not always true.

# Passlib
needs: passwords

## start
Passlib is a Python library for passwords. It offers many methods under the same two commands, `hash` and `verify`. You choose once which method is used, and can change it later.

## example
A power adapter for travelling. The device always has the same plug, no matter which socket is in the wall. If the country changes, you only change the adapter.

## inside
`CryptContext(schemes=["bcrypt"], deprecated="auto")` sets which methods are accepted, and which one is current. `verify` recognises from the stored line which method was used. So old and new passwords can exist side by side.

`needs_update` tells you if a hash uses an old method. At the next login, you have the password for a moment, and can hash it again in the new way. This is how you move without bothering anybody.

Passlib has hardly been maintained for years, and new versions of bcrypt cause warnings or errors with it. For new projects, many take `argon2-cffi`, `bcrypt` or `pwdlib`. If your project uses Passlib, know this. It is an honest drawback for the interview.

## simpler
Two commands for all methods: `hash` and `verify`.

## another
Think of a locksmith who knows all the good locks, and can still open your old one. When a better lock comes out, they change yours the next time you come by.

## remember
`hash` when signing up, `verify` when logging in.
Old methods can be replaced step by step.
It is hardly maintained any more. Name this openly.

## cards
Q: What is the advantage of Passlib's `CryptContext`?
A: The method can be changed later, and old hashes still work.
Q: How do you move all users to a better method?
A: At the next login: check with the old one, then hash again with the new one.
Q: What is a drawback of Passlib?
A: It is hardly maintained, and has trouble with new versions of bcrypt.

## check
? Why can't you convert all passwords to a new method overnight?
+ You don't know the passwords, only the hashes | You only have them for a moment at the login.
- It would take several months, because each hash is slow | It is impossible, not expensive.
- Passlib forbids it | No tool could do it.

# React Router
needs: routing, components

## start
React by itself knows no addresses. React Router looks at the address in the browser and shows the component that belongs to it. When you click a link, it changes the address and the content without loading the page again.

## example
A theatre with a revolving stage. The audience stays seated, and the building stays the same. Only the scenery is turned. Without a router, the whole theatre would be pulled down and rebuilt for every scene.

## inside
`<Route path="/products/:id" element={<Product />} />` connects a pattern with a component. In it, `useParams()` gives the `id`. `<Outlet />` marks the place in a frame where the inner page appears.

`<Link>` stops the normal behaviour of a link and uses the History API of the browser: the address changes, but no request is sent.

A protected route, such as `<PrivateRoute>`, only hides the page. The data has to be protected by the server, because anybody can ask the API without your page.

After a reload on `/products/7`, the browser asks the *server* for this address. It must answer with `index.html` for all of them, otherwise there is a 404.

## simpler
A list: "with this address, show this component".

## another
Think of a book with coloured tabs. You jump to another chapter without closing the book and getting a new one. And you can tell a friend: "Open the blue tab", and they see the same page.

## remember
`path` is the pattern, `element` is the component.
`<Link>` instead of `<a>`, otherwise the whole page is loaded again.
A hidden page is not a protected one.

## cards
Q: What does `useParams()` give you?
A: The variable parts of the address, for example the `id` from `/products/:id`.
Q: Why `<Link>` instead of `<a>`?
A: `<a>` loads the whole page again, and the state is lost.
Q: Why does the server have to send `index.html` for every address?
A: After a reload, the browser asks the server, which doesn't know the addresses of React Router.

## check
? A page for administrators is hidden with `<AdminRoute>`. Is the data safe?
+ Only if the server checks the role too | The API can be asked without the page.
- Yes, because nobody else can open the address | They don't need the page to send a request.
- Yes, React Router encrypts it | It only decides what is drawn.

# Tailwind CSS
needs: components

## start
Normally you invent a name for each element and write its look in a separate CSS file. With Tailwind, you write the look directly on the element, with small ready-made classes: `p-4` is space inside, `text-lg` is larger text, `bg-blue-600` is a blue background.

## example
Building with a fixed set of Lego bricks instead of carving each piece yourself. There are only certain sizes and colours. This sounds like a limit, but it is exactly why everything fits together in the end, even if three people build.

## inside
Tailwind searches your files for class names, and writes only those that it finds into the CSS file. That's why it stays small. And that's why `"bg-" + color` doesn't work: Tailwind never sees the finished name. You have to write whole names, for example in a list.

`md:flex` means: from a medium screen width on. Without such a prefix, a class holds for all sizes, so you begin with the phone. `hover:` and `dark:` work the same way.

If the same twenty classes stand in ten places, you don't make a new CSS class. You make a component.

## simpler
Small ready-made classes instead of a CSS file of your own.

## another
Think of a spice rack instead of ready-made sauces. Each jar does one small thing: salt, pepper, chili. You mix directly in the pan, and see at once what is in it. Whoever isn't used to it finds the many jars confusing at first.

## remember
One class, one small task.
Only names that are written out in full are found.
Repeats belong in a component.

## cards
Q: Why does `"text-" + color` not work with Tailwind?
A: Tailwind searches the files for complete names. It never sees one that is put together.
Q: What does `md:p-8` mean?
A: From a medium screen width on, the space inside is 8 units.
Q: How do you avoid repeating long lists of classes?
A: Put the element into a component.

## check
? Why is the finished CSS file small, although Tailwind knows thousands of classes?
+ Only the classes that are used get into it | They are searched for in your files.
- The browser loads the other classes later, when a page needs them | There is no rest.
- The classes are encrypted | They are normal CSS.

# Axios
needs: api, async

## start
Axios sends requests, from the browser or from Node.js. The browser can do that itself with `fetch`. Axios takes a few steps off your hands: it turns JSON into objects by itself, and treats 404 and 500 as errors.

## example
Sending a parcel yourself, or handing it to a service. You can do it yourself: box, label, post office. The service does it for you, always sticks the same sender on it, and calls you when something goes wrong.

## inside
`const { data } = await axios.get("/orders")` gives you the finished data. With `fetch`, there are two steps: check `response.ok`, and then `await response.json()`. Who forgets the first step takes an error message for data.

With `axios.create({ baseURL })`, you set things once for all requests. **Interceptors** run before each request or after each answer. This is where a token is often attached, or people are sent to the login page after a 401.

With an error, `error.response` holds the answer of the server. If it is missing, there was no answer at all, for example because the network was gone.

## simpler
A more comfortable `fetch`.

## another
Think of a phone with saved settings. The area code is added by itself, your number is shown each time, and if nobody answers, it tells you clearly. You could dial everything by hand as well. It would only take longer, and you would forget something one day.

## remember
JSON is converted automatically and lies in `data`.
Status codes from 400 throw an error.
An interceptor changes all requests in one place.

## cards
Q: What does Axios do differently from `fetch` with a 404?
A: It throws an error. `fetch` doesn't, and you have to check `response.ok`.
Q: What is an interceptor?
A: A function that runs with every request or answer, for example to attach the token.
Q: Is Axios necessary?
A: No, `fetch` can do the same with a bit more code. Good reasons are interceptors and shared settings.

## check
? `catch (error)` runs, and `error.response` is `undefined`. What happened?
+ No answer came at all | The network, the address or CORS is the problem.
- The server answered with 500 | Then `error.response.status` would be 500.
- Everything worked | Then `catch` wouldn't run.

# TanStack Query
needs: effects, waiting, cache

## start
Loading data in React means: a loading state, an error state, not asking twice, loading again when something has changed. TanStack Query (formerly React Query) does all this. You say how the data is fetched and what it is called.

## example
A newspaper stand that orders by itself. You ask for a paper. If there is one, you get it at once, and in the background it checks whether there is a newer issue. If five people want the same paper, only one is ordered.

## inside
`useQuery({ queryKey: ["orders", id], queryFn: ... })`. The key is the name in the cache. Everything the request depends on belongs in it. If the `id` changes, it is another entry.

Data counts as out of date immediately (`staleTime: 0`). It is still shown, but loaded again in the background, for example when the window gets the focus. That's why some people are surprised by "too many" requests.

After a change with `useMutation`, you call `invalidateQueries(["orders"])`: "this is out of date, please fetch it again". If you forget this, the old list stays on the screen.

Server data belongs here, and pure page data, such as an open menu, belongs in the normal state.

## simpler
It fetches, remembers, and refreshes data for you.

## another
Think of a flatmate who remembers what is in the fridge. You ask "Is there milk?", and they answer at once, and go to look whether it is still true. If not, they correct themselves a moment later.

## remember
The key contains everything the data depends on.
After a change: `invalidateQueries`.
It looks after data from the server, not after an open menu.

## cards
Q: What is the `queryKey` for?
A: It is the name in the cache. If it changes, other data is loaded.
Q: How does the list get the new value after a change?
A: With `invalidateQueries`: it is marked as out of date and loaded again.
Q: What does it save you compared with `useEffect` and `fetch`?
A: Your own code for loading, errors, repeats, double requests and the cache.

## check
? The key is `["product"]`, and the page shows different products. What goes wrong?
+ All products share one entry in the cache | The `id` belongs in the key: `["product", id]`.
- Nothing, the id is recognised automatically | Only the key counts.
- It loads all products at once | It loads one and shows it everywhere.

# Nodemailer
needs: api, settings

## start
Nodemailer sends e-mails from a Node.js server. It doesn't do the delivery itself, but hands them to a mail server, for example Gmail or a special service, just like the mail program on your phone.

## example
You write a letter and put it into the letter box. You don't carry it to the receiver yourself. If you use somebody else's letter box and post a thousand letters a day, the owner will lock it.

## inside
A `transport` holds the address of the mail server and the login. `sendMail({ from, to, subject, html })` hands the mail over. The protocol behind it is called SMTP.

With Gmail, your normal password doesn't work. You need an app password, and it belongs in an environment variable.

"Handed over" doesn't mean "arrived". Whether a mail lands in spam depends on whether the sender's domain is confirmed (SPF, DKIM). Sending can take seconds, so it shouldn't hold up the answer to the visitor.

If you put text from a form into `html`, you have to escape it. Otherwise strangers can send whatever they like in your name.

## simpler
Your server writes the letter, and a mail server delivers it.

## another
Think of an assistant who puts letters into envelopes, writes the address on them and takes them to the post office. The post office is still somebody else. Without a contract with one, the letters stay on the desk.

## remember
Sending belongs on the server, because of the login.
The password belongs in an environment variable.
Handed over isn't the same as arrived.

## cards
Q: Why can't the browser send the mail itself?
A: The login for the mail server would be visible to every visitor.
Q: Why may mails land in spam?
A: The domain of the sender isn't confirmed, or too many are sent from a normal mailbox.
Q: Why shouldn't the visitor wait for the sending?
A: It can take seconds or fail. It is better done in the background.

## check
? Text from a contact form is put into the HTML of the mail without escaping. What can happen?
+ Strangers put links and pictures of their own into your mail | It then looks as if it came from you.
- The mail is sent twice, once as a text and once as a page, and costs more | It has nothing to do with that.
- Nothing, mails are only text | With `html`, they are like small web pages.

# Stripe
needs: api, failures

## start
Stripe takes over payments. Your page sends the customer to a payment page of Stripe, the card is checked there, and Stripe tells your server the result. The card number never reaches your project.

## example
A shop without its own cash box, next to a bank. The customer pays at the bank's counter. The bank then calls you: "Customer 88 has paid." You only hand over the goods after this call, and not because the customer says "I have paid".

## inside
The server creates a payment (a Checkout Session or a Payment Intent) with the amount. The amount has to be calculated on the server, because the browser could change it.

After the payment, the customer comes back to your page. But they may also close the window before. That's why Stripe calls an address on your server as well: a **webhook**. Only this one counts as proof. You check its signature with a secret, because otherwise anybody could send you "paid".

A webhook may come twice, or in another order. So the number of the event is stored, and a second one is ignored.

There are two keys: the public one (`pk_...`) for the browser and the secret one (`sk_...`) for the server. With `sk_test_...` you can try everything with test cards, without real money.

## simpler
Stripe takes the money, and tells your server when it is there.

## another
Think of paying in a department store. You don't give your card to the person who sells the shoes. You go to the cashier, and come back with a receipt. The shop only needs the receipt, and never sees your card.

## remember
The amount is calculated on the server.
Only the signed webhook proves the payment.
A webhook may come twice, and must not count twice.

## cards
Q: How does your server know for certain that somebody has paid?
A: Through the webhook from Stripe, whose signature it checks.
Q: Why isn't the return of the customer to the success page enough?
A: Anybody can open this page, and some close the window before.
Q: What must happen if the same webhook comes twice?
A: Nothing the second time. The number of the event is stored and compared.

## check
? The browser sends the price to your server, and it takes exactly this one. What can happen?
+ Somebody pays 1 cent for everything | The server must look up the price itself.
- Stripe compares it with your shop and corrects it | Stripe doesn't know your products' prices.
- The payment gets slower | The danger is a wrong amount.

# Socket.IO
needs: realtime

## start
Socket.IO keeps a connection between browser and server open. Both can send messages at any time. It is made for chats, live displays and games.

## example
A walkie-talkie instead of letters. Both hold it in their hand, and whoever has something to say speaks. Rooms are like channels: only those who have set the same channel hear it.

## inside
`socket.emit("message", text)` sends, and `socket.on("message", ...)` receives. With `io.to("room-7").emit(...)`, the server reaches everybody in a room.

It isn't a plain WebSocket, but a protocol on top of it. It begins with normal requests if necessary, connects again by itself, and gives messages names. Therefore, both sides need Socket.IO, and an ordinary WebSocket client can't talk to it.

After a break, messages may have been lost. An important chat stores them in the database, and asks for the missing ones after connecting again.

With several servers, they need an adapter, usually with Redis, so that a message reaches people on the other server too.

Check at the start who is connecting, and with each event whether they may do it. `socket.on("delete", ...)` is a door just like a route.

## simpler
A connection that stays open, and messages with names.

## another
Think of a phone call instead of letters. With letters you have to ask each time: "Is there any news?" On the phone, both can speak whenever something happens. But the line stays busy for as long as you talk.

## remember
`emit` sends, `on` receives, rooms reach groups.
Both sides need Socket.IO.
Each event has to be checked like a normal request.

## cards
Q: What does Socket.IO add to a plain WebSocket?
A: Connecting again by itself, named messages, rooms, and another way if a WebSocket isn't possible.
Q: What do you need with several servers?
A: An adapter, for example with Redis, so that messages reach people on the other servers.
Q: Can messages get lost?
A: Yes, during a break. Important ones have to be stored in the database.

## check
? How does a message reach only the people in one chat room?
+ `io.to("room-7").emit(...)` | They joined this room before with `socket.join`.
- `io.emit(...)` | That reaches everybody who is connected.
- With a separate server per room | One server can have many rooms.

# Zod
needs: validation, types

## start
With Zod, you describe what data should look like: `z.object({ name: z.string().min(1), age: z.number().int() })`. While the program runs, it compares real data with it. TypeScript can't do that, because its types are gone by then.

## example
TypeScript is the building plan on which a door 2 metres high is drawn. Zod is the person who really stands at the building site and measures the delivered door. The plan can be perfect, and the delivery still wrong.

## inside
`schema.parse(data)` gives the checked data back or throws an error. `safeParse` throws nothing, but gives `{ success, data, error }`. The error names each field with its reason.

`z.infer<typeof schema>` makes the TypeScript type from it. So you write the description only once, and the two can't drift apart.

By default, unknown fields are cut off. So a smuggled-in `isAdmin: true` doesn't get through, as long as you go on with the *result* of `parse`, and not with the original data.

## simpler
A template that is laid over the data. Whatever doesn't fit is reported.

## another
Think of the height check at a roller coaster. Before anybody gets in, they stand next to the line. Whoever doesn't fit hears why, and stays outside. Inside, nobody has to check again.

## remember
TypeScript checks while you write, Zod while the program runs.
`parse` throws an error, `safeParse` gives a result.
Go on with the checked result, not with the original data.

## cards
Q: Why do you need Zod if you have TypeScript?
A: Types are gone when the program runs. Data from outside has to be checked at that time.
Q: What does `z.infer` do?
A: It makes the TypeScript type from the schema, so you describe everything only once.
Q: What is the difference between `parse` and `safeParse`?
A: `parse` throws an error. `safeParse` gives an object with `success`.

## check
? `schema.parse(req.body)` runs, but then the code saves `req.body`. What is wrong?
+ Additional fields still get through | Only the result of `parse` is cleaned.
- Nothing, because everything in it was checked | The known fields are right, but unknown ones are still in it.
- `parse` deletes the data | It gives back a clean copy.

# Drizzle
needs: orm, types

## start
Drizzle connects TypeScript with an SQL database. You describe the tables in TypeScript, and write queries that look almost like SQL. In return, you know exactly what is sent.

## example
A phrase book, not an interpreter. You still speak the foreign language yourself, but it prevents mistakes in spelling. Whoever knows no SQL finds it harder than Prisma. Whoever knows SQL feels at home.

## inside
`db.select().from(users).where(eq(users.email, email))` becomes exactly one SQL query, with the value as a parameter. The types come directly from the description of the tables, without a step that makes code first.

`drizzle-kit generate` compares the description with the last state and writes a migration as SQL. You can read it before you carry it out, and you should.

The template `sql` with backticks passes values on safely. `sql.raw` doesn't, so text from users must never go in there.

## simpler
SQL in TypeScript, with checking.

## another
Think of cooking from a recipe instead of ordering a finished dish. You still see every step, but your scales warn you when you take salt instead of sugar.

## remember
Tables and types stand in one TypeScript file.
One call is one query, and nothing is hidden.
Values in `sql` are safe, `sql.raw` isn't.

## cards
Q: How is Drizzle different from Prisma?
A: The tables are described in TypeScript, there is no step that makes a client, and the queries are close to SQL.
Q: Where do the types of the rows come from?
A: Directly from the description of the tables in TypeScript.
Q: What must you watch out for with `sql.raw`?
A: It passes the text on unchecked, so nothing from users may go in.

## check
? You add a column in the TypeScript file. Is it in the database now?
+ No, a migration has to be made and carried out | The file only describes how it should be.
- Yes, because Drizzle compares both with every query that is sent | The database doesn't read your file.
- Only after restarting the browser | The browser has nothing to do with it.

# TypeORM
needs: orm, classes, decorators

## start
TypeORM connects classes with tables. Above the class stands `@Entity()`, and above each field `@Column()`. It fits well into projects made of classes, such as those with NestJS.

## example
Labels on moving boxes: "kitchen", "fragile", "belongs to box 3". The movers read the labels and know what to do. The things in the box don't change.

## inside
You get a repository for each entity, with `find`, `save` and so on. Relations are described with `@ManyToOne` and `@OneToMany`. They are loaded with `relations: ["user"]`. If you forget it, `order.user` is `undefined`.

`synchronize: true` changes the tables with every start so that they fit the classes. On your laptop that's convenient. On a real server, a renamed field means: delete the old column, with all its data, and create an empty new one. Use migrations there.

For more difficult questions, there is the QueryBuilder. Pass values as parameters (`:id`), and don't put them into the text.

## simpler
Labels on classes tell TypeORM which table belongs to them.

## another
Think of price tags in a shop. The tag hangs directly on the thing: name, size, price. The till reads the tag and doesn't have to know the thing itself. In TypeORM, these tags stand in your class, above each field.

## remember
`@Entity` and `@Column` describe the table.
Relations have to be named when loading.
Never `synchronize: true` on a real server.

## cards
Q: Why is `synchronize: true` dangerous on a real server?
A: It changes tables automatically, and can delete columns with data.
Q: Why is `order.user` `undefined`?
A: The relation wasn't loaded, for example with `relations: ["user"]`.
Q: What does `@Entity()` say?
A: This class belongs to a table in the database.

## check
? You rename the field `name` to `title` with `synchronize: true`. What can happen?
+ The column `name` is deleted with its data | TypeORM sees one missing and one new column, not a new name.
- Nothing, because it recognises that only the name has changed | It can't know that both mean the same.
- The class is changed back | The database follows the class, not the other way round.

# MyBatis
needs: orm

## start
MyBatis is a tool for Java with which you write the SQL yourself. MyBatis puts in the values, sends the query, and turns the rows into objects. It isn't a full ORM, but a mapper.

## example
You drive yourself, and MyBatis fills the tank and takes care of the parking. With JPA, you would sit in the back and say where you want to go. Driving yourself is more work, but you decide on each turn.

## inside
A mapper is an interface. For each method, there is SQL, either in an annotation or in an XML file. The result columns are assigned to the fields by their names.

The most important detail: `#{id}` becomes a parameter, and is safe. `${id}` puts the text straight into the SQL, and is open to injection. `${}` is only for things such as the name of a column, and then only from a fixed list.

With `<if>` and `<foreach>` in the XML, you can build queries that depend on what somebody searches for.

## simpler
You write the SQL, and MyBatis does the rest.

## another
Think of a speaker who reads out exactly the text that you wrote. You have full control over every word. But you also have to write every word.

## remember
Full control over every query.
`#{}` is safe, `${}` is dangerous.
Mistakes in the SQL only show when it runs.

## cards
Q: What is the difference between `#{}` and `${}`?
A: `#{}` passes the value as a parameter. `${}` puts it into the SQL as text, which allows injection.
Q: When is MyBatis better than JPA?
A: With complicated or carefully tuned queries, where you want to decide about every line of SQL.
Q: What is a mapper?
A: An interface whose methods are connected with SQL.

## check
? Which line is safe with a value from a user?
+ `WHERE name = #{name}` | It travels as a parameter.
- `WHERE name = '${name}'` | The text becomes part of the command.
- Both | Only one of them separates command and value.

# Redis
needs: cache

## start
Redis keeps data in the memory instead of on the disk. You store something under a name (the key) and get it back under this name, in far less than a thousandth of a second. It is often used as a helper next to the real database.

## example
Sticky notes on the edge of the screen. What you need all the time hangs there, and you find it at a glance. The files are in the cupboard. If the notes fall off, that's annoying, but nothing is lost, as long as nobody wrote down something important *only* there.

## inside
Redis can do more than texts: numbers that count up safely (`INCR`), lists, sets, and sorted lists, for example for a high score. A command always runs completely, before the next one begins. That's why counters are right, even if a hundred servers count at the same time.

`EXPIRE` gives an entry an end: after 60 seconds it is gone. This is how caches, rate limits and sessions work.

If the memory is full, Redis either refuses new entries or throws away old ones, depending on the setting. For a cache the second is right, for a queue it is a disaster.

It writes to the disk from time to time. After a crash, the last seconds may be missing.

## simpler
An extremely quick notebook in the memory.

## another
Think of a cook's small bowls next to the stove: salt, oil, chopped onions. They are filled from the store room, because walking there each time would take too long. If a bowl falls down, you fill it again. The store room is the real database.

## remember
Key and value, in the memory, very fast.
Good for caches, sessions, counters and queues.
Your project should also work, more slowly, if it is empty.

## cards
Q: Why is Redis so fast?
A: It keeps the data in the memory and does simple steps.
Q: What is Redis often used for?
A: Caches, sessions, rate limits and queues that several servers share.
Q: What does `EXPIRE` do?
A: It deletes an entry automatically after a certain time.

## check
? Redis restarts and is empty. What should happen in a good project?
+ It gets slower for a moment and fills up again | The truth is in the real database.
- All orders are lost, because they are only kept in Redis | Then they were in the wrong place.
- The project doesn't start any more | A cache must not be a condition for that.
