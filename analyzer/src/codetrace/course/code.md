# modules
needs: reading

## start
A project isn't one long text. It is divided into many files, and each file takes care of one topic: one for orders, one for logins, one for a button. Such a file is called a **module**.

The files need each other. The page with the shopping cart needs the function that calculates a total, and that function lives somewhere else. So the page says at the top: "I need this from that file." That line is an `import`. The other file has to agree that it may be used, and does so with an `export`.

If you want to know what a file is about, read its imports first. They are like the list of ingredients on a package.

## why
Imagine a book without chapters, 10,000 lines long. You search for one sentence, and two people can't write in it at the same time without disturbing each other. With files, you find things by their name, several people can work side by side, and a function that was written once can be used in ten places.

## example
In this kitchen, a drawer is a file, and the label on it is the name of the file. `export` means: this knife may be borrowed. A tool without `export` stays in the drawer, and nobody outside even knows it exists. `import` means: I take this knife out of that drawer.

Good kitchens put things together that are used together. If you find a screwdriver between the spoons, somebody was in a hurry. It is the same in code: a file called `date.js` shouldn't send e-mails.

## inside
The program begins with one file, the entry point. It reads the imports, goes to these files, reads their imports, and so on, until everything is collected. This makes a net of files, which is called the dependency graph. CodeTrace builds exactly this net to understand your project.

For the browser, a tool called a bundler, such as Vite or Webpack, packs this net into a few files, so that the visitor doesn't have to load 300 small ones.

## fails
"Module not found" means that the path is wrong or the package isn't installed. A frequent reason is a capital letter: Windows doesn't care whether a file is called `Button.js` or `button.js`, but the Linux server does. So it works at home and fails after the release.

## simpler
A project is a folder of helpers. `import` is asking a helper for something, `export` is a helper saying "you can have this".

## another
Think of a school. The maths teacher doesn't teach sport. If the maths class needs a ball, somebody asks the sports teacher. Each teacher is a file, and "may I borrow a ball?" is an import.

## remember
One file, one topic.
`import` takes something from another file, `export` allows others to take it.
A path with `./` or `@/` is a file of the project. A plain name is a package from outside.

## cards
Q: What does `import` do?
A: It takes something, such as a function, from another file or package.
Q: How do you see whether an import comes from your own project?
A: Its path begins with `./`, `../` or a short form like `@/`. A plain name is an installed package.
Q: Why is a project divided into many files?
A: So that things are easy to find, can be used again, and several people can work at once.

## check
? A function has no `export`. Who can use it?
+ Only the code in the same file | Without `export`, other files can't see it. This is useful for helpers that nobody else should touch.
- Every file of the project that knows its name | Other files need an `export` to take it.
- Nobody | The file itself can always use its own functions.
? What does `import express from "express"` bring in?
+ A package that was installed | A plain name without `./` means a package.
- The file `express.js` in the same folder | For that, it would have to say `./express.js`.
- The whole internet | It takes one package from your computer.

# async
needs: reading, webapp

## start
Some instructions are finished at once, such as adding two numbers. Others take time, because the answer comes from somewhere else: a database, another server, a disk. "Time" means a few thousandths of a second here. For a computer that is an eternity: it could do millions of other things meanwhile.

So there are two ways to deal with it. The program can stand still until the answer arrives. Or it can say: "I have asked. As soon as the answer is here, go on at this line. Until then, do something else." The second way is called **asynchronous**, short async.

You recognise it by two words. `async` stands in front of a function that may wait. `await` stands in front of the thing it waits for.

## why
A server often answers hundreds of people. If it stood still each time one of them needs something from the database, the other 99 would wait for nothing. With `await`, only the one function pauses, and the server takes care of somebody else in the meantime.

In the browser, it is the same. If the page stood still while it loads data, you couldn't scroll or click. It would look as if it had crashed.

## example
In this picture, the waiter is your program, the kitchen is the database, and each table is a visitor. The order slip that the waiter keeps is called a **promise**: it isn't the food, but a promise that food will come. `await` means that this table waits for its food. The waiter doesn't.

A bad waiter, who stands in front of the kitchen and stares at the cook, is what programmers call *blocking*. Nobody else gets anything, although the waiter isn't doing any work.

## inside
Node.js and the browser have one worker and a list of things to do, the event loop. When a function reaches `await`, it is put aside together with its variables. When the answer arrives, the rest of the function is put on the list and continues when its turn comes.

That's why the order of two awaits matters. `await a(); await b();` does one after the other: two times 100 milliseconds make 200. `await Promise.all([a(), b()])` starts both and waits for both: about 100. This is allowed whenever the second one doesn't need the result of the first.

## fails
If you forget `await`, you don't get the user, but the promise of a user. `user.name` is then `undefined`, without any error message. That is one of the most frequent bugs of all.

If the thing you wait for fails, `await` throws an error at this line. Without a `try` and `catch` around it, the error travels upwards. In older versions of Express, the visitor then gets no answer at all and waits forever.

## simpler
`await` is "wait here for the answer, but let others go on". Like taking a number at an office: you sit down, and meanwhile other people are served.

## another
You put laundry into the machine. You don't sit in front of it for an hour. You start it, cook something, and when it beeps, you go on with hanging up the clothes. Starting the machine is the call, the beep is the answer, and "then hang up the clothes" is the code after `await`.

## remember
`await` pauses only this function, not the whole server.
Without `await`, you hold a promise and not the result.
Things that don't need each other can run together with `Promise.all`.
A failed `await` throws an error, so it needs a `try` and `catch` somewhere.

## cards
Q: What does `await` do?
A: It pauses this function until the answer is there. Meanwhile, the program does other work.
Q: What is a promise?
A: A placeholder for a result that comes later. It ends well or with an error.
Q: What happens if you forget `await` in front of a database call?
A: You get the promise and not the data, so its fields are `undefined`.
Q: How do you wait for two independent queries as fast as possible?
A: Start both and use `Promise.all`. Then it takes only as long as the slower one.

## check
? A server handles one request that waits 2 seconds for the database, with `await`. What happens to other visitors?
+ They are served meanwhile | Only the function with the `await` pauses. The event loop goes on.
- They all wait 2 seconds | That would happen with a long calculation, not with `await`.
- They get an error | Waiting is normal and no error.
? `const user = findUser(id);` and then `user.name` is `undefined`, although the user exists. Why?
+ `await` is missing, so `user` is only a promise | The code goes on before the answer is there.
- The database is switched off, so there are no users at all | Then there would be an error, not an empty name.
- `const` can't hold users | `const` can hold any value.

# callbacks
needs: reading

## start
In JavaScript and Python, a function is a value, just like a number. You can put it into a variable, and you can hand it to another function. A function that is handed over so that somebody else can call it later is called a **callback**.

You see it whenever something should happen "when": when the button is clicked, when the timer is over, for each entry of a list. You write *what* should happen. Somebody else decides *when*.

`button.onClick(save)` is a good example. Look closely: it says `save`, not `save()`. With the round brackets, the function would run at once. Without them, you hand it over like a tool.

## why
The person who wrote the button couldn't know what your button should do. So there has to be a gap that you fill. Callbacks are these gaps. They make it possible to write general tools, such as "do this for each entry", which work with every kind of entry.

## example
Your phone number is the callback. The parcel service is the function that you give it to. You don't know when the call will come, and the parcel service doesn't know what you are going to do then. Each side only knows its own half, and that's enough.

Handing over `save()` instead of `save` is like doing the thing immediately and giving the parcel service your finished result, instead of your number.

## inside
A callback remembers the place where it was born. If it uses a variable from the function around it, it can still use it later, even when that function ended long ago. This backpack of variables is called a closure. That's how a click handler still knows which product it belongs to.

Short functions are often written directly at the place where they are handed over: `(user) => user.name`. The arrow means "becomes": a user goes in, the name comes out.

## fails
If the callback runs immediately when the page opens, somebody probably wrote round brackets where they don't belong. If it works with an old value, it carries an old backpack: it was created before the value changed.

## simpler
You give somebody a note: "when this happens, do that". The note is the callback.

## another
You set an alarm clock. You decide that music should play, and at which time. The clock does the waiting, and at 7 it does what you prepared. "Play music" is the callback, and `setTimeout` is the clock.

## remember
A callback is a function that you hand over, and that somebody else calls.
`save` hands the function over, `save()` runs it now.
A callback remembers the variables from the place where it was written.

## cards
Q: What is a callback?
A: A function that you hand to another function, which calls it at the right moment.
Q: What is the difference between `onClick={save}` and `onClick={save()}`?
A: The first hands over the function. The second runs it at once, while the page is drawn.
Q: What is a closure?
A: A function together with the variables from the place where it was created.

## check
? A page saves the form as soon as it opens, without any click. What is the likely reason?
+ `save()` was written instead of `save` | The brackets run the function immediately.
- The button lies over the whole page and catches everything | The size changes nothing about when code runs.
- The database clicked the button | Only code in the page can call the function.
? In `users.map((user) => user.name)`, who calls the arrow function?
+ `map`, once for each user | You only describe what should happen to one of them.
- You, by hand, in the line after the `map` | You hand it over, and never call it yourself.
- Nobody | Then the result would be empty.

# lists
needs: callbacks

## start
Programs work with lists all the time: a list of products, of messages, of students. And they nearly always want one of three things: change each entry, keep only some entries, or make one result from all of them.

`map` changes each entry and gives back a new list of the same length. `filter` keeps the entries that pass a test. `reduce` goes through the list and builds one single result, such as a sum. There are a few more, for example `find`, which gives you the first entry that fits.

All of them get a callback that describes what to do with *one* entry. The method does the rest.

## why
You could write a `for` loop each time. That works, but the reader has to go through all the lines to find out what happens. With `filter`, the first word already says it: some entries will be left out. The original list isn't changed either, so other parts of the program that use it get no surprise.

## example
On this conveyor belt, the pieces are the entries of the list. The station `map` paints each piece: ten go in, ten come out. `filter` is the inspector who takes the broken ones off the belt: ten go in, perhaps seven come out. `reduce` is the machine at the end that melts everything into one block.

The stations can stand one behind the other: first take out the sold products, then take only the names. In code: `products.filter((p) => p.stock > 0).map((p) => p.name)`.

## inside
Each of these methods is a loop inside. `filter` creates an empty list, calls your callback with the first entry, looks whether true comes back, adds the entry if so, and goes on. So `filter` followed by `map` runs through the list twice. For a few thousand entries, nobody notices. For millions, one loop is better.

It is much more expensive to load a million entries from the database and then use `filter`. The database can filter by itself, and then only the right entries have to travel.

## fails
If `map` gives you a list full of `undefined`, the callback doesn't return anything: with curly brackets after the arrow, you have to write `return` yourself. If you see "map is not a function", the thing in front of the dot is no list. Often the data isn't loaded yet.

## simpler
`map` changes every one, `filter` keeps some, `reduce` makes one out of all.

## another
You have a pile of photos. Making a black and white copy of each is `map`. Keeping only the ones with your friends is `filter`. Making one collage from all of them is `reduce`.

## remember
`map`: the same number of entries, each changed.
`filter`: the same entries, but fewer.
`reduce`: one result from the whole list.
The original list stays as it was.

## cards
Q: What does `map` give back?
A: A new list with the same number of entries, each one changed by your function.
Q: How do `filter` and `find` differ?
A: `filter` gives a list of all entries that fit. `find` gives only the first one.
Q: Why should the database filter, and not `filter` in the code?
A: Otherwise every entry has to be loaded first, although most are thrown away.

## check
? You have 8 products and want the names of those that cost less than 20. What do you write?
+ First `filter`, then `map` | First keep the cheap ones, then take the name of each.
- Only `map` | It always gives 8 results back, also for the expensive ones.
- First `reduce`, and after that `filter` | After `reduce`, there is no list any more.
? A list has 5 entries. How many does it have after `list.map(...)`?
+ Still 5, and the new list has 5 as well | `map` leaves the original alone and makes a new list of the same length.
- Fewer, because `map` leaves out what doesn't fit the callback | That is how `filter` works.
- 1 | That would be `reduce`.

# unpacking
needs: reading

## start
Objects hold several values. If you need three of them, you could write `product.name`, `product.price` and `product.stock` again and again. Shorter is to take them out once: `const { name, price, stock } = product`. From then on, `name` and the others are normal variables. This is called **destructuring**.

The curly brackets on the left aren't an object here. They are a pattern: "look inside, and give me the things with these names".

The three dots `...` do the opposite or the rest. `{ ...product, price: 10 }` makes a copy of the product, but with another price. `{ name, ...others }` takes the name out and puts everything else into `others`.

## why
It saves typing, but the main reason is reading. The first line of a function like `function Card({ title, image })` tells you at once what it needs. Without it, you would have to search the whole function for `props.something`.

Copying with `...` has another reason: many tools, such as React, only notice a change if they get a *new* object. If you change the old one, nothing is drawn again.

## example
The parcel is the object. Destructuring means that you unpack the things on the table, each at its own place, and then work without the box. The dots mean: "and everything else goes into this bag".

A copy with `...` is like photocopying a form and changing one field on the copy. The original stays in the folder, untouched.

## inside
The copy made by `...` is flat. If the product holds another object inside, such as `product.maker`, then both copies point to the *same* maker. Change the maker's name in one, and it changes in the other. For small, flat objects that doesn't matter. For deep ones, you have to copy the inner level too.

You can also set a value for the case that something is missing: `{ page = 1 }` means "take `page`, and if it isn't there, use 1".

## fails
If you unpack something that doesn't exist, you get "Cannot destructure property of undefined". This happens, for example, when a function that needs an object is called without one. And if the name is misspelled, you get no error at all, just `undefined`.

## simpler
Instead of reaching into the bag each time, you take out what you need at the start and lay it on the table.

## another
You come home from shopping. You take milk and eggs out of the bag and put them into the fridge, and leave everything else in the bag for later. In code: `const { milk, eggs, ...rest } = bag`.

## remember
`const { a, b } = thing` takes `a` and `b` out of `thing`.
`{ ...thing, a: 1 }` makes a copy with a different `a`.
The copy is flat: objects inside are shared, not copied.

## cards
Q: What does `const { name } = user` do?
A: It takes the value `name` out of the object `user` and puts it into a variable with the same name.
Q: What does `{ ...order, paid: true }` give you?
A: A copy of `order` in which `paid` is true. The original isn't changed.
Q: Why does React need a copy instead of a changed object?
A: It compares old and new. If it is the same object, it sees no change and draws nothing.

## check
? `const copy = { ...user }` and then `copy.name = "Bo"`. What is `user.name`?
+ Still the old name | The copy is a new object, and `name` is a simple value in it.
- "Bo", because both are the same object | That would happen without the copy, with `const copy = user`.
- Empty | Copying doesn't remove anything from the original.
? What does `function List({ items })` tell you?
+ The function gets an object and takes `items` out of it | The pattern in the brackets unpacks the argument.
- The function gives back `items` | What it gives back stands after `return`.
- The function has no arguments, and creates a list with the name `items` | It has one: an object.

# missing
needs: reading

## start
Sometimes there is nothing where you expect something. A user has no picture. A search finds nothing. The data is still on its way. Programs have a special value for this: `null` or `undefined` in JavaScript, `None` in Python, `null` in Java.

"Nothing" isn't the same as zero or an empty text. Zero is a number: somebody counted and found none. `undefined` means that nobody ever put anything there.

The problem begins when the code goes on as if something were there. `user.name` is fine as long as `user` exists. If `user` is `undefined`, opening it with a dot stops the program. So wherever something can be missing, code needs a plan B.

## why
This one mistake is probably the most frequent reason for crashes in the world. The man who invented the empty reference in 1965 later called it his "billion dollar mistake". Data from people, databases and other servers is never as complete as you hope. Good code expects that.

## example
In this picture, the door is the variable, and somebody who opens is the value. `user.name` means: ring, and ask the person for their name. If nobody lives there, you can't ask anybody.

`user?.name` means: ring, and if nobody opens, just go home with empty hands instead of standing there forever. And `user?.name ?? "Guest"` means: if you come home with empty hands, use the name "Guest".

## inside
There is a trap with older code. `count || 10` uses 10 whenever `count` counts as "false", and in JavaScript zero and the empty text count as false too. So a real zero turns into 10. The newer `count ?? 10` only reacts to `null` and `undefined`. That's why good code today uses `??` for plan B.

In TypeScript, the type can say that something may be missing: `User | undefined`. Then the compiler complains until you have checked it. The mistake is found while you write and not when a visitor is there.

## fails
You see "Cannot read properties of undefined (reading 'name')". Read it like this: something in front of `.name` was empty. Now ask *why* it was empty: not loaded yet, not found, or a typing mistake in the name? Writing `?.` everywhere hides the message, but it doesn't answer this question.

## simpler
Before you open a box, look whether there is a box.

## another
You want to call a friend, and look in your contacts. If there is no number, you don't press "call" on nothing. You write a message instead. Checking first, and having a second way, is all that this is about.

## remember
`undefined`: never set. `null`: empty on purpose.
`?.` stops quietly if something is missing, `??` gives a plan B.
`??` keeps a real zero, `||` replaces it.
Find out why something is empty before you hide it.

## cards
Q: What does `user?.name` do if `user` is `undefined`?
A: It gives `undefined` instead of an error.
Q: What is the difference between `||` and `??`?
A: `||` also replaces 0 and empty texts. `??` only replaces `null` and `undefined`.
Q: What is the difference between `null` and 0?
A: 0 is a value that somebody counted. `null` means that there is no value.

## check
? A shop shows "10 in stock" for a product that is sold out. The code says `stock || 10`. Why?
+ 0 counts as false, so `||` uses 10 | With `stock ?? 10`, the zero would stay.
- The database returned an old number by mistake | The database says 0. The code replaces it.
- `||` adds the numbers | It chooses one of them, it doesn't add.
? What is the best first step after "Cannot read properties of undefined"?
+ Find out why the thing before the dot is empty | Perhaps it isn't loaded yet, or wasn't found. The repair depends on that.
- Put `?.` behind every name, so that the message disappears | The message disappears, but the reason stays.
- Restart the computer | The same code would fail again.

# errors
needs: async

## start
Things go wrong: the network fails, a file is missing, somebody types letters where a number belongs. When code notices that it can't go on, it **throws an error**. The normal order stops, and the program looks for somebody who takes care of it.

That somebody is a `catch` block. It belongs to a `try` block: "Try these lines. If something goes wrong in them, do this instead." Python says `try` and `except`.

If nobody catches the error, the program ends, or the framework takes over and answers with "500, internal server error".

## why
Without errors, a failed step would go unnoticed. The money would be taken, the order wouldn't be saved, and everyone would believe that all is well. An error stops the work at the right place. And handling errors properly is what separates a demo from a real product, because in a demo nothing ever fails.

## example
The act on the trapeze is the code in `try`. Falling is the error. The net is `catch`: the show doesn't end with an ambulance, but with a bow and a second try.

But a net of paper is worse than none, because everybody feels safe. An empty `catch {}` is such a net: the error is caught, nobody hears of it, and the audience wonders why the artist has vanished.

## inside
A thrown error travels backwards through the functions. If the current one has no `catch`, it ends at once, and the one that called it gets the error, and so on. So a single `catch` high up can take care of many functions. Many servers do exactly this: the functions throw, and one central place turns errors into answers.

`finally` is the third block. It runs in any case, whether it worked or not, for example to hide the loading sign or to close a file.

## fails
Two mistakes are common. Too little: no `catch`, and the visitor sees a white page or a technical text that also tells attackers something. Too much: everything is caught and hidden, and you search for days because nothing is written down anywhere. The middle way is: tell the visitor something kind, write the details into the log, and only catch what you can do something about.

## simpler
`try` is "do this". `catch` is "and if it doesn't work, do that instead".

## another
You bake a cake and find out that there are no eggs. That is the error. You could throw everything away (the program ends). You could go on without eggs and serve something strange (the error is ignored). Or you had thought of it before: "if there are no eggs, bake bread" (that is `catch`).

## remember
An error stops the normal order and looks for a `catch`.
Never leave a `catch` empty: at least write the error down.
The visitor gets a kind message, the log gets the details.
`finally` runs in every case.

## cards
Q: What happens to an error that nobody catches?
A: It travels up through the calling functions. In the end the program stops, or the server answers with 500.
Q: Why is an empty `catch` dangerous?
A: The error disappears without a trace, and nobody finds out that something is broken.
Q: What should the visitor see, and what belongs in the log?
A: The visitor: a clear, kind message. The log: the technical details.
Q: What is `finally` for?
A: For steps that must run whether it worked or not, such as closing a file.

## check
? A function saves an order in a `try` block, and `catch` is empty. Saving fails. What does the visitor believe?
+ That it worked | Nothing tells them otherwise. That's why an empty `catch` is so dangerous.
- That it failed | Somebody would have to show a message in `catch`.
- That the page has crashed | The error was caught, so the page goes on.
? Why shouldn't the error text of the database be shown to visitors?
+ It confuses them and helps attackers | It can reveal names of tables or paths. It belongs in the log.
- It is usually too long for the screen of a phone | The length isn't the problem.
- Databases have no error texts | They do, and they are very detailed.

# types
needs: reading

## start
Every value has a kind: 20 is a number, "Ada" is a text, `true` is a yes or no. This kind is called its **type**. With numbers you can calculate, with texts you can't, and if you mix them up, strange things happen: in JavaScript, `"5" + 1` is `"51"`.

In some languages, such as Java, you must write down the type of everything. JavaScript and Python let you go without. TypeScript is JavaScript plus types: you may write down what a value looks like, and a checker compares your whole code with it before anything runs.

`function total(items: Item[]): number` reads as: this function gets a list of items and gives back a number. If somebody gives it a text, the editor underlines it in red.

## why
Without types, you find the mistake when the program runs, perhaps only at the one visitor who has no phone number. With types, you find it while you type. They are also a description that is never out of date, because the checker makes sure of it. And your editor can offer you the right names after each dot.

## example
The plug is the value, and the socket is the function. If they don't fit, you notice it before any electricity flows. Without shapes, you could stick everything into everything, and you would only learn from the smoke that it was wrong.

An **interface** in TypeScript is the drawing of a plug: "it has a `name`, which is a text, and a `price`, which is a number."

## inside
Browsers don't understand TypeScript. Before the program runs, the types are removed, and what remains is plain JavaScript. So types protect you while you write, but not while the program runs. If a server sends you something else than you described, no type will stop it. For data from outside, you need a real check, for example with Zod.

The type `any` means "stop checking here". Each `any` is a hole in the fence. Interviewers sometimes search for the word in your project.

## fails
A red line in the editor isn't an attack. Read the last line of the message first. It usually says what was expected and what came. "Type 'undefined' is not assignable to type 'string'" means: this could be empty, and you haven't thought of that case.

## simpler
A type is a label that says what kind of thing is in the box, so that nobody pours soup into the shoebox.

## another
Forms on paper have fields such as "Date of birth: __ / __ / ____". The shape of the field tells you what to write, and the clerk sees at once if somebody wrote "yes" there. Types are such fields for values.

## remember
A type says what kind of value something is and what you can do with it.
TypeScript checks before the program runs, and the types are then removed.
Types don't check data from outside. That needs validation.
`any` switches the checking off.

## cards
Q: What does TypeScript add to JavaScript?
A: Types that are checked before the program runs.
Q: Do types protect you against wrong data from a server?
A: No. They are gone when the program runs. Data from outside has to be checked by code.
Q: What does `any` mean?
A: "Don't check this value." It takes away the protection.

## check
? TypeScript shows no error. Can the program still fail?
+ Yes, for example with unexpected data from outside | Types only check what is known while you write.
- No, because TypeScript has already tried out every possible input | It finds one kind of mistake, not all.
- Only in Internet Explorer | It has nothing to do with the browser.
? What is `"5" + 1` in JavaScript?
+ `"51"` | The number is turned into a text and added at the end. With types, you would notice the mix.
- 6 | Only if "5" had been turned into a number before.
- An error | JavaScript mixes them without complaint. That's the danger.

# classes
needs: reading

## start
Often, data and the functions that work with it belong together. An account has a balance, and you can pay in or take out. A **class** describes such a thing: which values it has, and what it can do. The functions in a class are called **methods**.

The class itself is only the plan. With `new Account("Ada")`, you make a real account from it: an **object**, also called an instance. You can make as many as you like, and each has its own balance.

Inside, the word `this` (in Python: `self`) means "the object that I am working for right now". `this.balance` is the balance of exactly this account.

## why
Without classes, you would have variables such as `adaBalance` and `boBalance` and functions that need to be told each time which one they should use. A class keeps things together that belong together. It can also protect its values: if only `withdraw` changes the balance, then the rule "never below zero" has to stand in one place only.

## example
The blueprint is the class. The houses are the objects. The blueprint says "there is a door", and each house has its own door that can be open or closed. If you paint one house red, the others stay as they are, and so does the blueprint.

The **constructor** is the building site: it runs once for each new house and sets what is there at the beginning, for example the address.

**Inheritance** means: take this blueprint, but with a garage. You only draw what is different.

## inside
All objects of a class share the methods and have their own values. When you call `account.withdraw(50)`, the language puts `account` into `this` and then runs the shared method.

In Java, everything stands in classes. In JavaScript and Python, you can choose. In modern React, components are functions, and you find classes mainly in older code. So "why no classes?" is a fair question, and "functions were enough, and React recommends them" is a fair answer.

## fails
In JavaScript, `this` can get lost. If you hand over a method as a callback, such as `button.onClick(account.withdraw)`, nobody tells it which account is meant, and `this` is `undefined`. Deep inheritance is another trap: if A comes from B, B from C and C from D, you need four files to understand one line.

## simpler
A class is a cookie cutter. The objects are the cookies. All have the same shape, and each can be decorated differently.

## another
A form for a membership is a class: fields for name and number, and a rule for how to end the membership. Each filled-in form is an object. A thousand members have a thousand forms, but there is only one template.

## remember
Class: the plan. Object: a real thing made from the plan.
A method is a function that belongs to a class.
`this` or `self` is the object that the method works for right now.
The constructor runs once for each new object.

## cards
Q: What is the difference between a class and an object?
A: The class is the plan. An object is one real thing made from it, with its own values.
Q: What does `this` (or `self`) mean?
A: The object for which the method is running right now.
Q: What does a constructor do?
A: It runs when an object is created and sets its first values.
Q: What is inheritance?
A: A class takes over everything from another class and adds or changes something.

## check
? You create two objects of the class `Account` and change the balance of the first. What happens to the second?
+ Nothing | Each object has its own values.
- It changes as well | They share the methods, but not the values.
- It is deleted | Objects don't influence each other just because they have the same class.
? Why should only the method `withdraw` change the balance?
+ So that the rules stand in one place | If many places change it, each of them has to know every rule.
- Because other functions are too slow | Speed isn't the reason.
- Because the computer forbids it | Many languages would allow it. It is a decision for order.

# decorators
needs: callbacks, classes

## start
Sometimes you see a line above a function that begins with an `@`, such as `@app.get("/users")` in Python or `@GetMapping("/users")` in Java. It isn't an instruction inside the function. It is a remark *about* the function, and a framework reads it.

`@app.get("/users")` means: "Dear framework, please run the function below whenever somebody asks for `/users`." The function itself knows nothing about it.

In Python, this is called a **decorator**, in Java an **annotation**. They work differently inside, but for reading code, you can treat them the same: a note for the framework.

## why
Without it, you would have a second list somewhere that says which function belongs to which address. If you rename a function, you forget the list. With the note directly above the function, both stand together, and you see at once what it is for.

The same trick is used for other things that shouldn't disturb the content: "only for logged-in users", "do everything in one transaction", "remember the result".

## example
The folder is your function. The sticky note doesn't change a single word in it. But the person at the reception reads "urgent" and treats the folder differently. The framework is this person.

A folder can have several notes. Then the order can matter: "check the ID card" should be read before "hand out the content".

## inside
In Python, a decorator is a function that takes your function and gives back another one. `@login_required` puts a wrapper around your function. The wrapper first looks whether somebody is logged in, and only then calls the original. So the name `profile` afterwards means the wrapped version.

In Java, an annotation does nothing at all by itself. When the server starts, Spring goes through all classes, reads the notes and sets everything up. If you put the note in a place where Spring doesn't look, nothing happens, and no error appears.

## fails
Forgetting a note is easy to overlook. A route without `@login_required` works perfectly, for everybody. This is a real security hole, and it doesn't show in any test that only tries it as a logged-in user.

## simpler
A line with `@` is a sticker on a function. It tells the framework how to treat it.

## another
Clothes have a label inside: "wash at 30 degrees". The label doesn't clean anything. It tells whoever washes how to handle the piece. `@app.get("/users")` is such a label.

## remember
A line with `@` says something about the function or class directly below it.
The framework reads it and acts on it, for example connects an address.
In Python it is a wrapper around the function, in Java a mark that the framework looks for.

## cards
Q: What does `@app.get("/users")` mean?
A: The framework should run the function below when a GET request for `/users` arrives.
Q: How does a Python decorator work inside?
A: It is a function that takes your function and gives back a new one, usually with something added around it.
Q: What is dangerous about a forgotten `@login_required`?
A: The page works for everybody, and no error tells you.

## check
? What happens if you remove `@app.post("/orders")` but leave the function?
+ The function still exists, but no request reaches it | The note connected the address with it.
- The function disappears, because it belongs to the decorator | A note doesn't contain the function.
- Nothing changes | Then who would tell the framework which address belongs to it?
? Who acts on `@GetMapping` in Java?
+ Spring, when the server starts | It searches the classes for such marks and sets up the addresses.
- The browser, as soon as it opens the page | It never sees the Java code.
- The database | It knows nothing of your classes.

# complexity
needs: lists

## start
A program that is fast with 10 entries can be terribly slow with 10,000. The question isn't "how many seconds?", because that depends on the computer. The better question is: **how does the work grow when there is more data?**

For this, there is a short way of writing called **big O**. O(n) means: twice as many entries, twice as much work. O(n²) means: twice as many entries, *four times* as much work. O(1) means: it doesn't matter how many there are. And O(log n) means: twice as many entries, just one step more.

The `n` is simply the number of entries.

## why
While developing, you have ten test entries, and everything is quick. Then real users come. With big O you can see in the code beforehand where it will hurt, without measuring. That's the reason why nearly every coding interview asks about it: it shows whether somebody thinks beyond their own laptop.

## example
Going through the unsorted pile card by card is O(n). In the sorted card box, you open it in the middle, see whether the name comes before or after, and forget the other half. Then you do the same again. A million cards need only about 20 such steps. That is O(log n).

And O(n²) is a party where everybody shakes hands with everybody. With 10 guests, that is 45 handshakes. With 100, it is already 4,950.

## inside
You can often read it from the loops. One loop over the list: O(n). A loop inside a loop over the same list: O(n²). Watch out for hidden loops: `includes`, `find` and `indexOf` go through the list as well. Inside a `for`, they make it O(n²), although you see only one loop.

The usual repair is a `Map` or a `Set` (in Python: a dictionary or a set). You go through the list once and put everything into it. After that, looking something up is O(1). Two loops one after the other are still O(n), because 2n grows just like n.

## fails
Nothing breaks. That's the treacherous thing. It only gets slower week by week, until requests take so long that they are cut off. The opposite mistake is to make a list of five entries "faster" with complicated code. Where n stays small, simple is better.

## simpler
Big O asks: if I have ten times as many things, do I have ten times as much work, a hundred times, or hardly any more?

## another
You look for a word in a book. Reading page by page is O(n). Using the index at the end is almost O(1). Comparing each page with every other page to find duplicates is O(n²), and you will never finish.

## remember
Big O describes how the work grows, not how long it takes.
A loop inside a loop is usually O(n²).
`find` and `includes` are hidden loops.
A `Map` or a `Set` turns a search into a quick look: O(1).

## cards
Q: What does O(n) mean?
A: The work grows in the same way as the number of entries: twice as many, twice as much work.
Q: Why is `includes` inside a loop a problem?
A: It searches the whole list itself, so together it becomes O(n²).
Q: How do you avoid searching a list again and again?
A: Put the entries into a `Map` or `Set` once. Looking something up there takes the same time however many there are.
Q: What is O(log n), for example?
A: Searching in sorted data by halving it each time. A million entries need about 20 steps.

## check
? An O(n²) function takes 1 second for 1,000 entries. How long for 10,000?
+ About 100 seconds | Ten times as many entries mean 10 × 10 = 100 times as much work.
- About 10 seconds | That would be O(n).
- Still 1 second | That would be O(1).
? Two loops stand one *after* the other over the same list. What is that?
+ O(n) | 2n grows just like n. Only nested loops multiply.
- O(n²) | That is a loop *inside* a loop.
- O(1) | The work clearly grows with the list.
