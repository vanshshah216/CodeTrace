# models
needs: database

## start
Before you save anything, you have to decide what it looks like. A product has a name, a price and a number in stock. An order has a customer, a date and a list of items. This plan is called a **data model**, and most projects write it down in code, in files that are often called "models" or "schema".

A model says three things about each field: its name, its kind (text, number, date, yes or no), and its rules. A rule can be "this must not be empty", "this must exist only once" or "if nothing is given, use 0".

One field is special: the **primary key**, mostly `id`. It is different for every entry and never changes, so that you can always say exactly which one you mean.

If you only have five minutes to understand a project that you don't know, read its models. They tell you what the project is about faster than anything else.

## why
Code can be rewritten in an afternoon. Data can't. After a year, there are 100,000 orders in the database, and each of them has the form that somebody chose at the beginning. That's why it is worth thinking about the models first.

Rules in the database are also the last line of defence. Your code may have a bug, and two programs may use the same database. If the database itself refuses an order without a customer, then such an order can't exist, no matter who made the mistake.

## example
In this filing cabinet, a drawer is a table (or a collection in MongoDB), and a sheet of paper is an entry. The printed form is the model: "Name: ____, Price: ____". A form with a field "Price" prevents that somebody writes a poem there.

If everybody wrote on blank paper, one would note "Price: 5", the next one "costs five euros", and a third one would forget it. Then try to add up all the prices.

## inside
In a relational database, the table itself knows the rules, and every entry has the same columns. In MongoDB, every document may look different. There, the rules usually stand in the code, for example in a Mongoose schema. That is flexible, but it means that old documents may lack fields that you added later. The code has to expect that.

If the model of a relational database changes, you need a **migration**: a small script such as "add a column `phone`". Migrations are kept in the project, so that every copy of the database can take the same steps in the same order.

Choose the kinds with care. Money isn't stored as a normal decimal number, because 0.1 + 0.2 gives 0.30000000000000004 in most languages. Use cents as whole numbers, or a decimal type.

## fails
If a rule is broken, the database refuses the entry, and the code gets an error, for example "duplicate key" when an e-mail address is already there. That is good, as long as the code turns it into a kind message. It gets worse when a rule is missing: then nothing fails, and the wrong data is found months later.

## simpler
A model is the form that every entry has to fill in.

## another
Think of a class register. Each student has a row, and there are columns for name, date of birth and grade. The number at the front is unique, because there may be two students called Ada. Nobody can simply invent a new column for just one child.

## remember
A model says which fields an entry has, of which kind, and with which rules.
The primary key identifies exactly one entry.
Rules in the database hold even if the code has a bug.
A migration changes the form of the database step by step.

## cards
Q: What is a data model?
A: The plan of what is stored: which things there are, which fields they have, and which rules apply.
Q: What is a migration?
A: A script that changes the structure of the database, such as adding a column, so that every copy takes the same step.
Q: Why should the database have rules if the code already checks everything?
A: Code can have bugs, and other programs may use the same database. The rule in the database always holds.
Q: Why isn't money stored as a normal decimal number?
A: Such numbers are not exact. Better are cents as whole numbers, or a decimal type.

## check
? Two people sign up with the same e-mail address at the same moment. What reliably prevents two accounts?
+ A rule in the database that the address is unique | The database checks it at the moment of saving, also for two requests at once.
- A check in the browser | Neither of the two browsers knows about the other one.
- Asking the database first whether the address exists | Both may ask before either has saved, and both hear "no".
? You add the field `phone` to a Mongoose schema. What about the old documents?
+ They don't have it, and the code must expect that | MongoDB doesn't change existing documents by itself.
- They all get an empty phone number at once, because the schema changed | Nobody fills them in automatically.
- They are deleted | Adding a field deletes nothing.

# relations
needs: models

## start
Things in a project belong together. An order belongs to a user. A user can have many orders. A student takes many courses, and a course has many students. These connections are called **relations**.

You don't write all the data of the user into each order. You write only the user's `id`. This note is called a **foreign key**: "the rest stands over there, under this number".

There are three kinds. **One to one**: one user, one profile. **One to many**: one user, many orders. The `id` stands on the side of the many. **Many to many**: students and courses. For this, a relational database needs a third table that holds the pairs: "student 3 takes course 7".

## why
If the address stood in each order, you would have to change fifty orders when somebody moves, and one would be forgotten. Then the database says two different things, and nobody knows which one is true. Storing everything only once is called **normalisation**.

But there is an important exception. The price that somebody paid belongs into the order as a copy. If the product gets more expensive tomorrow, yesterday's order must not change. It isn't the same information twice, it is a different one: "the price at that time".

## example
The library notes on the loan card only your number. If you move, one card is changed, the one with your address. All fifty loans are automatically right.

Many to many is like a dance class. Nobody writes the names of all partners on each person. There is one list: "Ada and Bo, Monday". Each line is a pair, and the line itself can hold something too, for example the day.

## inside
If you want an order together with the name of the customer, the database has to put the two tables together again. In SQL, this is called a **join**. In MongoDB, Mongoose has `populate`: it reads the orders first and then fetches the users that belong to them with a second question.

MongoDB offers a second way: you can put things directly *inside* a document, for example the items inside the order. This is good if they are always read together, belong to exactly one parent, and don't grow without end. Comments under a famous article would be a bad candidate, because a document may have at most 16 megabytes.

A relational database watches over its foreign keys: it refuses an order for a user that doesn't exist, and you can say what happens to the orders if a user is deleted. MongoDB doesn't do that by itself.

## fails
An order points to a user who was deleted. The code opens `order.user.name`, and the page crashes, because `user` is empty. Such notes to nowhere are called orphans. Either the database prevents them, or the code has to expect them.

## simpler
Instead of copying everything, you write down a number, and look up the rest where it stands.

## another
In your phone, a group chat doesn't hold copies of the contacts of all members. It only knows who belongs to it. If Ada gets a new picture, it changes in all groups at once, because there is only one Ada.

## remember
A foreign key is the `id` of another entry: a note that says where the rest stands.
One to many: the `id` stands on the side of the many.
Many to many needs a table with pairs.
Store everything only once, except when it is a picture of that moment, such as the price paid.

## cards
Q: What is a foreign key?
A: A field that holds the `id` of an entry in another table and so connects the two.
Q: How do you store a many-to-many relation in a relational database?
A: With a third table that holds the pairs, for example student and course.
Q: What is a join?
A: The database puts together rows from two tables that belong together.
Q: Why does an order store the price itself?
A: The price of the product may change later, but what the customer paid stays the same.
Q: When do you put things inside a MongoDB document instead of pointing to them?
A: When they are always read together, belong to one parent, and their number stays small.

## check
? One author writes many books. Where does the foreign key belong?
+ In the book: `author_id` | Each book has one author, so one number is enough. It stands on the side of the many.
- In the author: a list of all books | A relational column holds one value, and the list would grow without end.
- In both | Then the two could contradict each other.
? A user is deleted. What can happen to pages that show their orders?
+ They crash if they simply open `order.user.name` | The note points to nowhere. Code or database must handle this case.
- Nothing, because each order keeps its own copy of the whole user | Only the `id` stands there.
- The orders show the next user | An `id` isn't given to somebody else.

# orm
needs: models, classes

## start
A database speaks its own language, for example SQL. Your code speaks JavaScript or Python. An **ORM** is a library that translates between the two. Instead of writing `SELECT * FROM users WHERE id = 7`, you write `User.findById(7)` or `session.get(User, 7)`.

ORM means "object-relational mapper": it turns rows of a table into objects of your language, and back. For MongoDB, such a library is called an ODM, with a D for document. Mongoose is one. The idea is the same.

With it, you describe your models as classes or schemas in code, and the library makes the questions to the database.

## why
You write less, you stay in one language, and your editor can help you. The ORM also passes values separately from the question, which protects against SQL injection. And if you change from one relational database to another, much of the code can stay.

The price is that you no longer see what happens. One harmless line can send a hundred queries. That's why it is often said: use an ORM, but be able to read SQL.

## example
The interpreter is the ORM. You say "please bring me user 7", and they say it in the language of the database. For everyday things, this is wonderful.

With a complicated joke, the translation gets strange. For difficult questions, for example a report over ten tables, it is often better to speak the language of the database directly. Every ORM has a door for that.

## inside
When you change an object, the ORM often only remembers it. Only at `save()` or `commit()` does it compare what is new, and sends an `UPDATE` with exactly these fields.

Many ORMs load connected things only when you touch them. This is called lazy loading. It is comfortable and dangerous: if you go through a list of orders and open `order.user` each time, a question goes to the database each time. You say beforehand what you need instead, for example with `populate`, `include` or `joinedload`.

You can let the ORM print all its queries. Do that once in your own project. It is one of the most instructive hours you can spend.

## fails
The page is slow, and the code looks harmless: many small queries are hidden in it. Or something wasn't saved, because `commit()` is missing. Or the code and the real database have drifted apart, because a migration was forgotten: "column does not exist".

## simpler
An ORM lets you work with the database as if it were made of normal objects.

## another
A remote control for a heating system has a button "warm evening". Behind it, five valves are set. You don't need to know them. But if one room stays cold, it helps a lot to know that there are valves.

## remember
An ORM translates between objects in the code and entries in the database.
For MongoDB, it is called an ODM, such as Mongoose.
It saves work and hides queries. Look at what it really sends.
`save()` or `commit()` is the moment when something is really written.

## cards
Q: What does an ORM do?
A: It translates between objects in your code and rows in the database, so you rarely write SQL yourself.
Q: What is a drawback of an ORM?
A: You don't see the queries, so slow ones or far too many go unnoticed.
Q: What is lazy loading?
A: Connected entries are only fetched when the code touches them, often with one extra query each.
Q: How does an ORM protect against SQL injection?
A: It sends the values separately from the query, so they are never read as commands.

## check
? A colleague says: "With an ORM, I don't need to understand SQL." What do you answer?
+ For slow or complicated questions, you have to understand what is sent | The ORM only hides the queries. They still run.
- That's right, because the ORM always finds the best query by itself, whatever I write | It holds until the first page gets slow.
- An ORM works without a database | It translates. The database still does the work.
? You change `user.name`, and after a restart the old name is there again. What was probably forgotten?
+ `save()` or `commit()` | Before that, only the object in the memory is changed.
- An index on the name | It makes searching faster and saves nothing.
- A join | It connects tables when reading.

# indexes
needs: models, complexity

## start
You ask the database: "Which user has the e-mail address ada@example.com?" If it knows nothing else, it has to look at every single user, one after the other. With 100 users, you don't notice. With a million, it takes seconds.

An **index** is an extra list that is sorted by one field, with a note at each entry where the rest stands. With an index on `email`, the database needs only a few steps, no matter how many users there are.

You create it once, with a line such as `CREATE INDEX ON users (email)` or `index: true` in a schema. After that, the database looks after it by itself and uses it whenever it helps.

## why
Most slow pages in small projects have this one reason. It isn't the language, the framework or the server. A query simply has to look through everything. One line can turn two seconds into two milliseconds. There are few places in programming where so little work brings so much.

## example
A thick book without an index at the end: to find all places about "photosynthesis", you read 800 pages. With the index, you look under P, find "pages 212 and 430", and open them.

But the index has its price. The book gets thicker, and if the author adds a page, the index has to be updated as well. A book in which every single word stands in the index would be twice as thick, and hardly anybody would be helped.

## inside
Inside, an index is usually a **B-tree**. Imagine a signpost: "A to F on the left, G to M in the middle, N to Z on the right". Behind it is the next signpost, which is more exact. After three or four signposts, you are there, even among millions.

Primary keys have an index automatically, and fields that must be unique have one as well, because otherwise the database couldn't check it quickly. Foreign keys do *not* have one everywhere. In PostgreSQL, you have to add it yourself.

An index over two fields, such as `(customer, date)`, is sorted by the customer first. It helps with "all orders of customer 7, newest first", but not with "all orders of today".

If you want to know whether an index is used, ask with `EXPLAIN` in SQL or `.explain()` in MongoDB. "Seq Scan" or "COLLSCAN" means: it looked through everything.

## fails
A missing index breaks nothing. The project just gets slower, week by week. Too many indexes make writing slower, because each one has to be updated. And some questions can't use an index, for example "contains the word shoe somewhere in the text". For that, there is full-text search.

## simpler
An index is the alphabetical list at the end of a book, but for the database.

## another
In a big supermarket, signs hang above the aisles: "Aisle 7: pasta". Without them, you would walk along every shelf. The signs cost a bit of work whenever something moves, but thousands of customers profit from them each day.

## remember
Without an index, the database looks at every entry.
An index is a sorted extra list: reading gets fast, writing a little slower.
Primary keys and unique fields have one already.
`EXPLAIN` shows whether it is used.

## cards
Q: What does an index do?
A: It is a sorted extra list with which the database finds entries without looking at all of them.
Q: What does an index cost?
A: Space, and a bit of time with each change, because it has to be updated.
Q: Which fields should have an index?
A: Those you often search, sort or connect by, such as an e-mail address or a foreign key.
Q: How do you find out whether a query uses an index?
A: With `EXPLAIN` in SQL, or `.explain()` in MongoDB.

## check
? A search by e-mail gets slower and slower while the number of users grows. What do you try first?
+ An index on the e-mail address | Then the database no longer has to look at every user.
- A server with a faster processor and more memory | It would still look at every user, just a bit quicker.
- An index on every field | This makes each change slower, and most of them would never be used.
? Why don't you simply put an index on everything?
+ Each change has to update every index | Writing gets slower, and they need space.
- Databases allow only one index for each table | They allow many.
- Indexes delete old data | They only help with finding.

# loops
needs: orm, lists

## start
You want to show 100 orders, each with the name of its customer. The obvious way: fetch the orders, go through them in a loop, and fetch the customer for each one. That works, and it looks clean.

Count the questions to the database: one for the orders, and then 100 for the customers. That makes 101. This is called the **N+1 problem**: one query for the list, and N more for its N entries.

The solution is to ask once for all of them: "give me the customers with these 100 numbers". Then there are 2 questions instead of 101, no matter how long the list is.

## why
The database answers each small question quickly. But each one has to travel there and back. That is called a round trip, and takes perhaps 1 to 5 milliseconds, even if the answer is tiny. A hundred of them, one after another, easily take half a second. And while testing, you had only three orders, so nobody noticed.

It is one of the favourite topics in interviews, because it hides in code that looks perfectly fine.

## example
One trip to the shop takes ten minutes, no matter whether you buy one egg or twelve. Whoever drives for each egg isn't slow at shopping. They are slow at driving.

The list is what makes the difference. "Bring these twelve things" is one trip. In code, this list is `WHERE id IN (...)` or `$in`.

## inside
You recognise it by an `await` with a database call inside of `for` or `map`. It is harder to see with an ORM, because `order.customer.name` looks like a normal field, but sends a query.

There are three usual repairs. A **join** lets the database put everything together itself. `include`, `populate` or `selectinload` tells the ORM beforehand what you need. Or you collect the numbers, ask once, and put the answers into a `Map`, so that you can assign them quickly.

`Promise.all` is no real repair. The 100 questions then run at the same time, so the visitor waits for a shorter time. But the database still has 100 questions to answer, and its connections are all occupied.

## fails
Nothing breaks. The page just gets slower with every entry. When many visitors come at once, the connections to the database run out, and then other pages get slow too, although they have nothing to do with it.

## simpler
Don't ask a hundred times for one thing. Ask once for a hundred things.

## another
A teacher needs the birthdays of 30 students. She could phone the office 30 times. Or she sends the list once: "please write the date next to each name". The office has the same work, but the phone is only busy once.

## remember
N+1: one query for a list, and then one more for each entry.
Sign: a database call inside a loop.
Repair: ask for all of them at once, with a join, `include`, `populate` or `IN`.
`Promise.all` hides the waiting, but the number of queries stays.

## cards
Q: What is the N+1 problem?
A: One query loads a list, and then another query is sent for each entry of the list.
Q: How do you repair it?
A: Load everything that belongs to it in one query, for example with a join, `include`, `populate` or `IN (...)`.
Q: Why isn't it noticed while developing?
A: With three test entries, a few extra queries don't matter. With thousands, they do.
Q: Why is `Promise.all` no real solution?
A: The queries run at the same time, but there are just as many of them, and they occupy the database.

## check
? A page loads 50 articles and the author of each one in a loop. How many queries are that?
+ 51 | One for the list, and 50 for the authors.
- 50 | The query for the list is missing.
- 2 | That would be the repaired version.
? What is the best repair?
+ One query for all needed authors | Collect the numbers, ask once, assign the answers.
- A faster loop, such as `for` instead of `map` | The loop isn't slow, the trips to the database are.
- Showing only one article | Then the page doesn't do any more what it is for.

# transactions
needs: database, errors

## start
Some changes belong together. When you order something, an order is created *and* the stock gets smaller. If the first happens and the second doesn't, the shop sells things it doesn't have.

A **transaction** ties several steps together. Either all of them happen, or none of them. If something goes wrong in the middle, the database puts everything back as it was before.

You begin it, do the steps, and end it with **commit** ("yes, all of it is valid now"). If something fails, there is a **rollback** ("forget everything since the beginning").

## why
Between two steps, anything can happen: the server crashes, the network fails, another user changes the same entry. Without a transaction, you would have to tidy up yourself, exactly at the moment when everything is going wrong.

The second reason is several people at once. Two customers buy the last pair of shoes in the same second. Both read "1 in stock", both think "great", and both get an order. This is called a **race condition**: the result depends on who is faster by chance.

## example
You send 100 euros to a friend. Your account gets less, theirs gets more. If the power fails exactly in between, the money has left you and has arrived nowhere. No bank would survive that.

With a transaction, it works like handing something over at a counter: both hold it for a moment, and nobody lets go until the other one has it. If somebody lets go too early, the thing stays with the first person.

## inside
The guarantees have a short name: **ACID**. *Atomic*: all or nothing. *Consistent*: the rules hold before and after. *Isolated*: two transactions don't disturb each other. *Durable*: after the commit, it stays, even if the power fails.

A transaction alone doesn't solve the race for the last pair of shoes in every case. Often, one clever step is better: `UPDATE products SET stock = stock - 1 WHERE id = 7 AND stock > 0`. The database does this in one go. If no row was changed, there was nothing left. Reading first, calculating in the code, and then writing is the dangerous pattern.

MongoDB can do transactions too, but only if it runs as a replica set. A change to *one* document is always all or nothing there. That's why it often helps to put things that belong together into one document.

## fails
If transactions stay open for a long time, for example because the code waits for a payment service in the middle, others have to wait. If two wait for each other, that's a **deadlock**: the database notices it and cancels one of them. The code then has to try again.

And a transaction only reaches the database. An e-mail that was already sent doesn't come back with a rollback.

## simpler
Several changes in one package. Either the whole package arrives, or nothing does.

## another
A wedding: both have to say yes. If one says yes and the other one no, then nobody is half married. The moment after both answers is the commit.

## remember
A transaction: all steps, or none.
Commit makes it valid, rollback takes everything back.
Reading, calculating and writing back is dangerous when several people do it at once.
Things outside of the database, such as e-mails, aren't taken back.

## cards
Q: What is a transaction?
A: Several changes that happen completely or not at all.
Q: What is a race condition?
A: Two things run at the same time, and the result depends on which one happens to be faster.
Q: What does ACID stand for?
A: Atomic, consistent, isolated, durable: the guarantees of a transaction.
Q: How do you reduce the stock safely if several people buy at once?
A: In one step in the database, such as `stock = stock - 1` with the condition `stock > 0`.

## check
? The server crashes after the order was saved, but before the stock was reduced. Both were in one transaction without a commit. What is in the database?
+ Neither of the two | Without a commit, everything is taken back.
- Only the order, because it came first | That's exactly what the transaction prevents.
- Both | The second step never happened.
? Two people read "1 in stock" at the same moment, and both save "0 in stock" and an order. What is this called?
+ A race condition | Both decided with an old value. One step in the database with a condition prevents that.
- An N+1 problem, because two people ask | That is about too many queries.
- A rollback | Nothing was taken back here, that's the problem.

# pages
needs: database, api

## start
A shop has 50,000 products. Nobody wants to see them all at once, and no phone could show them. So the server sends only a part: the first 20, then the next 20. This is called **pagination**.

The simple way uses two numbers. `limit` says how many, and `offset` or `skip` says how many to leave out. Page 3 with 20 entries means: leave out 40, give me 20.

The second way uses a bookmark, the **cursor**: "give me 20 that come after the entry with number 4711". It is a little harder to build, but it stays fast and doesn't get confused.

## why
Without pagination, everything works at first. Then the list grows, the answer has ten megabytes, the server needs its whole memory for it, and the page hangs. The bad thing is that it doesn't break on the day you write it, but on the day you are successful.

## example
A search engine tells you "about 4 million results", and shows ten. It knows that you will find what you need among them, or type something else.

The bookmark is like reading a book. "Continue after page 212" works at once. "Leave out the first 212 pages" sounds the same, but imagine that you have to turn each page over to count them.

## inside
And that is exactly what the database does with `offset`. For page 5,000, it reads 100,000 entries and throws them all away before it gives you 20. So the pages further back get slower and slower.

There is another problem. If a new product is added while you look at page 1, everything moves by one. The last entry of page 1 then appears again as the first one of page 2. With a cursor, this can't happen, because it doesn't count from the beginning.

In return, you can't jump to "page 37" with a cursor. For endless scrolling, that doesn't matter. For a table with page numbers, `offset` is often the honest choice.

In both cases, you need a fixed order, for example by date and then by `id`. Without one, the database may give a different order each time.

And set an upper limit. Otherwise somebody asks for `?limit=1000000`.

## fails
Entries appear twice or are missing (something was added in between, or there is no clear order). The last pages are slow (large `offset`). And the total number, "page 1 of 2,500", is sometimes more expensive than the page itself, because everything has to be counted.

## simpler
Don't bring the whole pile. Bring twenty, and more if somebody asks for it.

## another
A waiter in a restaurant with 300 dishes doesn't recite all of them. He gives you a menu with pages. And if you say "what comes after the soups?", he turns to that place, instead of counting from the first page.

## remember
Never send a list that can grow without a limit.
`limit` and `offset`: easy, can jump, gets slow further back.
Cursor: "after this entry", always fast, can't jump.
Always sort clearly, and set an upper limit.

## cards
Q: What is pagination?
A: A long list is sent in parts instead of all at once.
Q: What is the drawback of `offset`?
A: The database reads all the skipped entries first, so pages further back get slower.
Q: How does a cursor work?
A: The client says after which entry it wants to go on, and the database jumps right there.
Q: Why does a paginated list need a fixed order?
A: Otherwise entries may appear twice or be missing between two pages.

## check
? An app scrolls endlessly through messages, and new ones come in all the time. What fits better?
+ A cursor | It goes on after the last message, no matter what is added at the top.
- `offset` | New messages move everything, and some would appear twice.
- Loading all messages at once | The list grows without end.
? Page 1 with 20 entries has `offset` 0. Which one does page 4 have?
+ 60 | Three pages with 20 entries each are skipped.
- 80 | That would be page 5.
- 4 | `offset` counts entries, not pages.
