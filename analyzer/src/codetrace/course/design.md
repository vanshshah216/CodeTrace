# parts
needs: front-back, api, database

## start
The **architecture** of a project is the answer to three questions: which parts are there, what is each one responsible for, and how do they talk to each other? You can draw it on a napkin: a few boxes and arrows.

Most web projects have three boxes. The client is the browser or the app. The server has the rules. The database keeps everything. The arrows between them are requests and queries. Sometimes there are more boxes: a service for payments, a store for pictures, a cache.

"Draw the architecture of your project" is one of the most frequent requests in interviews. People who can do this in two minutes, and can say at each arrow what travels along it, have already won half of the conversation.

## why
Architecture is about the decisions that are hard to change later. The colour of a button can be changed at any time. That the browser talks directly to the database, or that there are ten small servers instead of one, is hard to undo after a year.

A good architecture isn't the one with the most boxes. It is the simplest one that does what is needed. Every box is something that can fail, that somebody has to look after, and that you have to be able to explain.

## example
In the shop, the counter is the frontend, the staff are the backend, and the storeroom is the database. Customers don't walk into the storeroom, although it would be quicker for them. The staff know what belongs together, and who has paid.

If the shop grows, you don't build a second city. You add another till, or a separate counter for parcels. You add exactly the part that is missing.

## inside
How do you find the architecture in code that you don't know? Look at four places. The list of packages tells you which technologies there are. The models tell you what is stored. The routes tell you what can be asked. And the settings tell you which other services are contacted.

At each arrow, you can ask the same three questions: what travels here? What happens if it doesn't arrive? Who checks whether it is allowed? If you know the answers for your own project, hardly any question can surprise you.

In newer frameworks, two boxes can live in one project. A Next.js project has the server and the frontend in the same folder. They are still two places where code runs, and it stays important to know which line runs where.

## fails
You recognise a bad architecture by the fact that small changes hurt: a new field has to be added in twelve places. Or that a part everybody needs is allowed to fail without a plan. Or that nobody can say why a box exists at all.

## simpler
Which parts are there, what does each one do, and who talks to whom?

## another
A city map: districts, streets, and bridges. You don't need to know each house to find your way. But you should know that there is only one bridge, and what happens if it is closed.

## remember
Architecture: the parts, their jobs, and their connections.
The usual three: client, server, database.
Ask at each arrow: what travels, what if it fails, who checks?
The best architecture is the simplest one that is enough.

## cards
Q: What does the architecture of a project describe?
A: Its parts, what each one is responsible for, and how they talk to each other.
Q: Which three parts do most web projects have?
A: The client (browser), the server and the database.
Q: What can you ask at each arrow of an architecture drawing?
A: What travels here, what happens if it fails, and who checks whether it is allowed.
Q: Why aren't more parts automatically better?
A: Each part can fail and has to be looked after. It needs a reason.

## check
? An interviewer says "Draw the architecture of your project". What do you begin with?
+ The few main parts and the arrows between them | First the overview, then details where they ask for them.
- The list of all files and folders, sorted by their size | Nobody can follow that. Files are details.
- The colours of the user interface | That is design, not architecture.
? Which reason for an additional part is good?
+ "Sending mails took 3 seconds, and visitors had to wait for it" | It solves a real problem that somebody noticed.
- "Big companies have it as well, so it must be a good idea for us too" | They have other problems than you.
- "It looks good in the drawing" | Then you will have to look after it without any benefit.

# scaling
needs: parts, database

## start
Your project works with ten visitors. What happens with ten thousand? **Scaling** means: making it able to handle more.

There are two directions. **Vertical** means a stronger computer: more memory, more processors. **Horizontal** means more computers that share the work. In front of them stands a **load balancer**, which sends each visitor to one that is free.

Before you do anything, you look for the **bottleneck**: the one place that holds up all the others. Making something faster that isn't the bottleneck changes nothing.

## why
The stronger computer is the simple solution, and it is often right. You change nothing in the code. But at some point there is no bigger one, and if this one computer fails, everything is down. Several computers can replace each other. In return, your code has to be able to deal with the next request landing somewhere else.

## example
A faster cashier is vertical scaling. More tills are horizontal scaling. The person who says "till 3, please" is the load balancer.

If the cashier keeps your shopping list in his head, you have to go back to the same one each time. That's a server that remembers something, for example logins in its memory. If the list is on your card, any till will do. Servers like that are called **stateless**, and they are the condition for more tills.

And if the queue isn't at the tills but at the only lift, then ten more tills are useless. The lift is the bottleneck.

## inside
In most projects, it isn't the server that is the bottleneck, but the database. The usual steps, from cheap to expensive: find slow queries and add an index. Remove N+1. Keep frequent answers in a cache. Do slow things later in a queue. Take a stronger database. Then copies for reading. And only at the very end, divide the data between several databases.

To be stateless, a server mustn't keep anything important for itself: sessions go into a common store or into a token, uploaded files into an object storage, counters into Redis.

A useful sentence for interviews is: "First I would measure where it gets slow." It is right in nearly every case, and shows that you don't guess.

## fails
With two servers, half of the visitors are suddenly logged out again and again: the sessions are in the memory of one of them. Pictures appear only sometimes: they are on the disk of one. Ten new servers make everything slower: each opens connections to the same database, which was already the bottleneck.

## simpler
Either a stronger helper, or more helpers. More helpers only work if it doesn't matter who helps you.

## another
Moving house: one very strong friend, or ten normal ones? Ten are better, as long as the staircase is wide enough. If only one person at a time fits through, the staircase is the bottleneck, and eight people stand around.

## remember
Vertical: a stronger computer. Horizontal: more computers.
Horizontal only works if the servers are stateless.
Measure first where the bottleneck is. It is often the database.
Index, cache and queue come before more servers.

## cards
Q: What is the difference between vertical and horizontal scaling?
A: Vertical: one stronger computer. Horizontal: several computers that share the work.
Q: What does a load balancer do?
A: It distributes the requests to several servers.
Q: What does stateless mean for a server?
A: It keeps nothing important in its own memory, so any server can answer any request.
Q: What is a bottleneck?
A: The slowest place, which holds up everything else. Only improving that one helps.

## check
? You add a second server. Now some visitors are logged out all the time. Why?
+ The sessions are in the memory of one server | The other one doesn't know them. They belong in a common store.
- The two servers have different passwords for the same visitor | They are normal, if the servers are stateless.
- The passwords are too short | It has nothing to do with them.
? A page takes 3 seconds, and 2.9 of them are one database query. What helps?
+ Improving this query, for example with an index | It is the bottleneck.
- A second web server, so that each one only has half of the visitors | It would wait for the same query.
- Smaller pictures | They aren't the slow part here.

# cache
needs: database, http

## start
Some answers are needed all the time and hardly ever change: the start page, the list of categories, the exchange rate of today. Calculating them anew for each visitor is wasted work. A **cache** keeps the finished answer ready.

The process is always the same. The program first looks into the cache. If the answer is there (a "hit"), it takes it. If not (a "miss"), it asks the database, puts the result into the cache, and then answers.

There are caches everywhere: in the browser, in between on the way (a **CDN**, which keeps files close to the visitors), and on the server, often with Redis.

## why
Reading from the memory takes less than a thousandth of a second. A difficult query can take a hundred times as long. If a page is opened 10,000 times an hour and kept for one minute, the database only has to work 60 times instead of 10,000.

But a cache is a copy, and copies go out of date. There is a well-known joke that there are only two hard things in computer science, and one of them is knowing when a cache is out of date. So only use one if you have measured that something is slow.

## example
The baker puts bread on the counter in the morning. Whoever comes gets it at once. If he baked for each customer, everybody would wait for an hour.

But when does the bread have to go? "After one day" is an expiry time. "As soon as there is a new recipe" is throwing it away on purpose. And if he forgets both, he sells yesterday's bread and smiles.

## inside
The expiry time is called **TTL**, "time to live". It is the simplest way: the answer is at most this old. For a list of articles, five minutes are fine. For the number of the last tickets in stock, not even one second is.

The second way is to delete it on purpose: whenever a product is changed, its entry in the cache is removed. This is exact, but you have to think of it in every place that changes a product.

Pay attention to the name under which something is kept. If the page "my orders" is stored under `/orders`, without the user in the name, the next visitor sees the orders of a stranger. This has happened to well-known companies.

And if a very popular entry runs out, a thousand visitors ask for it in the same moment, and all of them go to the database. This is called a cache stampede. Usually, one is allowed to calculate it anew while the others get the old answer.

## fails
"I changed it, but the old version is still shown" is nearly always a cache, often the one in your own browser. If the cache is down, everything should still work, only slower. If it doesn't, you have made a second database out of it by accident.

## simpler
Keep what is asked for often within reach, and throw it away before it goes bad.

## another
You look up a phone number and write it on a piece of paper next to the phone. Next time, you don't have to search. But if the number changes, the paper is wrong, and it doesn't tell you.

## remember
A cache is a finished answer that is kept close by.
Hit: it was there. Miss: ask, and put it in.
TTL says how old an answer may get.
Private data must never lie under a common name.
Measure first, then cache.

## cards
Q: What is a cache?
A: A fast place that keeps finished answers, so that they don't have to be calculated each time.
Q: What does TTL mean?
A: "Time to live": how long an entry is valid in the cache.
Q: What is the biggest problem with caches?
A: Knowing when the copy is out of date, and removing it in time.
Q: What is a CDN?
A: Servers all over the world that keep files such as pictures close to the visitors.
Q: What happens if a personal page is cached under a common name?
A: The next visitor gets to see the data of somebody else.

## check
? What is suited best to be kept for five minutes?
+ The list of the most read articles | It is the same for everybody, and a few minutes don't matter.
- The balance of a bank account, because people look at it often | It must be right at every moment, and is private.
- The password check | Here, an old answer would be dangerous.
? The cache server fails. What should happen?
+ The page gets slower, but works | The truth is in the database. The cache is only a copy.
- Everything stops, so that nobody sees wrong data | Then the project depends on something that should only help.
- The orders are deleted | They are in the database.

# queues
needs: async, api

## start
Some things take long: sending 500 e-mails, making a video smaller, asking an AI. If the visitor has to wait for it, the page hangs, and at some point the connection breaks.

But often, nobody has to wait. The server writes the task on a list and answers at once: "it's being done". This list is called a **queue**. A second program, the **worker**, takes one task after the other from it and does it. One entry of the list is a **job**.

## why
There are three advantages. The visitor gets an answer at once. If a hundred tasks come at the same time, they wait in line instead of crushing the server. And if something fails, for example because the mail service is down, the task is still on the list, and can be tried again.

The price: the answer "it's being done" isn't the same as "it's done". The page has to show later how it went. And you have one more part that has to run.

## example
At the dry cleaner's, you get a ticket. The ticket is the number of the job. You ask later, "is number 88 ready?", or you get a message.

The person at the counter doesn't clean anything. In the back, two people work through the rail with the coats. If there is a lot to do before Christmas, a third one is hired in the back. The counter stays as it was.

## inside
Where is the list? Often in Redis (with BullMQ, Celery or similar), in a separate service such as RabbitMQ, or simply in a table of the database that you already have. The last one is often enough, and one part less.

Two workers mustn't take the same job. So a worker marks a job as taken in one single step. If it then dies in the middle, somebody has to notice, and give the job back after a while.

But maybe it had already sent the e-mail and died just before it could tick off the job. Then the second one sends it again. Most queues promise "at least once", not "exactly once". So a job has to be **idempotent**: doing it twice must not do any harm. For example, it first checks whether this mail was already sent.

A job that fails every time must not be tried forever. After a few tries, it goes on a separate list that a person looks at: the dead letter queue.

## fails
The list grows faster than it is worked off: more workers are needed, or less work. The worker isn't running at all: everything looks fine for visitors, only nothing happens. So it should be watched how old the oldest job is.

## simpler
Write it on the list, say thank you, and let somebody else do it in the background.

## another
In a restaurant, orders hang on a rail in the kitchen. The waiter puts up a new one and goes on. The cooks take one after the other. If a waiter had to stand next to the pan each time, the restaurant would have one table.

## remember
Slow things that nobody has to wait for go into a queue.
A worker takes the jobs and does them in the background.
A job may run twice, so it must not do harm twice.
After several failures, a person has to look at it.

## cards
Q: What must a job in a queue be able to survive?
A: That it runs twice. A worker can crash after the work and before it ticks the job off.
Q: What is a queue for?
A: Slow tasks are put on a list and done in the background, so that the visitor doesn't have to wait.
Q: What does a worker do?
A: It takes jobs from the queue and does them.
Q: Why must a job be idempotent?
A: It can happen that it runs twice, for example after a crash. That must not do any harm.
Q: What is a dead letter queue?
A: The place for jobs that failed several times, so that a person can look at them.

## check
? What belongs in a queue?
+ Sending a confirmation by e-mail | It takes time, may fail, and the visitor doesn't have to wait for it.
- Checking the password at the login | The visitor needs the answer right now.
- Showing the start page | It has to come at once.
? A worker sends an invoice and crashes before it ticks off the job. What happens then?
+ Another one sends the invoice again, if the job doesn't check that | That's why jobs have to be idempotent.
- The queue notices the crash, takes the invoice back, and nobody receives anything | A mail that was sent can't be taken back.
- Nothing ever happens again | The job is still on the list and is given to somebody again.

# copies
needs: scaling, transactions

## start
One database on one computer has two weaknesses: it can break down, and at some point it can't keep up any more. There are two ideas against this, and they are often confused.

**Replication** means: the same data exists several times. One database takes the changes, and passes them on to its copies. Anybody can read from the copies. If the first one fails, a copy takes over.

**Sharding** means: the data is divided up. Customers with A to M are here, those with N to Z are there. No computer has everything. So each one has less to do, but none can replace the other.

## why
Most projects read far more often than they write: a hundred people look at a product, and one buys it. Copies for reading help exactly there. Sharding is only needed when even writing gets too much for one computer, or the data no longer fits. For a student project, both are practically never necessary. But being able to say *why not yet* is a good answer.

## example
Ten people have a copy of the lecture notes. So ten can be asked at the same time, and it doesn't matter if one is ill. If the professor corrects a mistake, it takes until the evening before everybody has it. Until then, two people can get two different answers.

Sharding is different: Ada has chapters 1 to 5, and Bo has 6 to 10. Each one carries only half. But whoever wants something from both has to ask twice, and if Bo is ill, chapters 6 to 10 are gone.

## inside
The delay between the first database and the copies is called replication lag. Usually it is a few milliseconds, sometimes seconds. It causes a typical bug: somebody changes their profile, the page reloads and reads from a copy, and the old name is there. So after writing, you read from the first one for a moment.

If you accept that all copies will be the same *at some point*, but not at once, this is called **eventual consistency**. For likes, that's fine. For an account balance, it isn't.

The **CAP theorem** says: if the connection between the copies breaks, you have to choose. Either everybody may go on, and the answers may differ. Or some have to wait until the connection is back, and then the answers are right. You can't have both during such a break.

## fails
If the first one fails, changes that weren't passed on yet may be lost. If two believe that they are the first one, they write different truths. And with sharding, a badly chosen rule sends almost everything to one computer, for example if you divide by country and nearly all customers live in the same one.

A copy isn't a backup. If somebody deletes everything by accident, all the copies delete it too, within milliseconds.

## simpler
Replication: several people have the same book. Sharding: the book is torn into parts, and everybody has another one.

## another
Traffic lights in a city: every crossing shows its own light, and all follow the same plan. If the central office changes the plan, it reaches one crossing after the other. For a short time, some still follow the old one.

## remember
Replication: the same data several times, good for reading and for failures.
Sharding: divided data, good for very much writing.
Copies lag behind a little: eventual consistency.
A copy doesn't replace a backup.

## cards
Q: What is the difference between replication and sharding?
A: Replication keeps the same data several times. Sharding divides it between several databases.
Q: What is eventual consistency?
A: All copies become the same at some point, but not immediately.
Q: What does the CAP theorem say?
A: If the connection between the copies breaks, you have to choose between always getting an answer and always getting the right one.
Q: Why is a replica no backup?
A: A mistake such as deleting everything reaches the copies within moments.

## check
? Somebody changes their name and sees the old one after reloading. The database has copies for reading. Why?
+ The page read from a copy that didn't have the change yet | That is the replication lag.
- The change was refused, because the main database was busy at that moment | Then there would have been an error message.
- The database was sharded | It would still be the same entry, just in one place.
? A shop has 1,000 products and slow pages. Does it need sharding?
+ No, first look for slow queries and missing indexes | 1,000 entries fit easily into one database.
- Yes, because 1,000 products are too many for a single database | Sharding makes a lot more complicated and doesn't repair a slow query.
- Yes, one database per product | Then every overview would have to ask 1,000 databases.

# failures
needs: errors, api

## start
As soon as your project talks to other computers, it can happen that one doesn't answer. The network breaks, the payment service is overloaded, the database restarts. This isn't an exception. With enough requests, it happens every day.

**Fault tolerance** means: one part fails, and the rest goes on as well as it can. There are three simple tools for that. A **timeout** says how long you wait. A **retry** tries again. And a **fallback** is plan B, for example "recommendations are currently not available" instead of an empty page.

## why
Without a timeout, a request to a dead service waits for a very long time. Meanwhile it occupies a place. Then the next one waits, and the next. After a minute, all places are taken, and your whole project is down, although only a small part of somebody else's has failed. This is called a cascading failure, and it is how small problems become big ones.

## example
You call a colleague. After ten rings, you hang up: that's the timeout. You try again after five minutes, then after half an hour: a retry with growing pauses. If you still can't reach them, you ask somebody else, or write a message: that is the fallback.

If you called every two seconds, the colleague would never be able to pick up, because the phone rings all the time. And if all 200 colleagues call again at exactly 9 o'clock, the switchboard collapses. That's why the pauses should be a little different for each one.

## inside
The growing pauses are called **exponential backoff**: 1, 2, 4, 8 seconds. The small random part in addition is called jitter.

You may only repeat what does no harm when it happens twice. If "pay 50 euros" got no answer, the payment may have gone through all the same. Payment services therefore accept an idempotency key: your own number for this payment. If the same number comes again, it is only done once.

A **circuit breaker** works like the fuse at home. If a service has failed five times in a row, you stop asking for 30 seconds and take the fallback at once. Then you let one request through as a test.

Ask for each part of your project: is there only one of it, and does everything stop if it fails? That is a **single point of failure**. In a small project, there are always some. It is important that you know which.

## fails
Too many retries make a problem worse: a service that is just getting up is pushed down again by all the repeated requests. A timeout that is too short cancels work that would have been finished in a moment. And a fallback that is never tested usually doesn't work on the day it is needed.

## simpler
Don't wait forever, try again with patience, and have a plan B.

## another
You plan a trip by train. You know how long you are willing to wait at the platform. You know the next connection. And you know a bus that takes longer but always runs. Whoever only knows the one train stands there helplessly.

## remember
Every request to another computer needs a timeout.
Retry with growing pauses, and only what does no harm twice.
A fallback is better than an empty page.
Know the single points of failure of your project.

## cards
Q: Why does each request to another service need a timeout?
A: Otherwise requests wait endlessly, occupy all places, and take the whole project down.
Q: What is exponential backoff?
A: The pause between two tries gets longer and longer, for example 1, 2, 4, 8 seconds.
Q: What does a circuit breaker do?
A: After several failures, it stops asking a service for a while and answers with plan B.
Q: What is a single point of failure?
A: A part that exists only once and whose failure stops everything.

## check
? A payment request gets no answer. What do you do?
+ Try again with the same idempotency key | So the service recognises the payment and doesn't charge it twice.
- Send it again without a key | The customer may pay twice.
- Tell the customer that everything is fine | You don't know that.
? The service for recommendations is down. What should the product page do?
+ Show the product without recommendations | The important part still works.
- Show an error page, so that nobody buys the wrong product | A side matter shouldn't stop the main one.
- Wait until the service is back | The visitor would see nothing for minutes.

# services
needs: parts

## start
You can build a backend as one program or as many. One program that does everything is called a **monolith**. Several small ones, each with its own job and often its own database, are called **microservices**: one for users, one for orders, one for payments. They talk to each other over the network.

There is a third way: **serverless**. You only write functions, and a provider starts them when somebody asks, and stops them again. You don't look after any server yourself. Vercel and AWS Lambda work like that.

"Monolith" sounds old-fashioned, but it isn't an insult. For most projects, and for nearly all student projects, it is the right decision.

## why
Microservices solve a problem of *people*. If 200 developers work on one program, they get in each other's way. With separate services, each team can release its own part without asking the others. One part can also be made bigger without the others.

The price is high. A call that was a normal function before now goes over the network, and can fail or be slow. A transaction over several databases is difficult. And to find a mistake, you have to look into five logs instead of one. Whoever works alone pays the price and gets nothing for it.

## example
The kitchen of a family is the monolith. Everything is close together, and everybody can reach everything. A hotel with 500 guests has a separate bakery, a cold kitchen and a pastry kitchen. They need order slips, trolleys and a person who coordinates.

If a family built five kitchens, they would spend the day running back and forth with slips. If the hotel had only one stove, everybody would wait. Neither is better. It depends on the number of guests and cooks.

## inside
There is a good middle way: the **modular monolith**. One program, but cleanly divided inside, with clear borders between orders, users and payments. If one part really has to become independent one day, you cut along these borders.

With serverless, an unused function goes to sleep. The first visitor afterwards waits a little longer, because it has to start: a cold start. These functions also remember nothing between two calls, and they may only run for a limited time. Many parallel functions can open more connections to a database than it can take, so a connection pooler is often placed in between.

## fails
The worst of both worlds is the *distributed monolith*: many services, but none works without the others, and all have to be released at the same time. You then have all the drawbacks of the network, and none of the freedom.

## simpler
One big program is simple. Many small ones are flexible, but have to be coordinated.

## another
Writing a school essay alone is faster than with ten people. An encyclopaedia, on the other hand, needs many authors, and then you need chapters, rules and an editor. Nobody hires an editor for an essay.

## remember
Monolith: one program, simple to build and to find mistakes in.
Microservices: independent parts, good for many teams, expensive to run.
Serverless: functions that only run when they are needed.
Begin with a well-ordered monolith, and divide it when there is a reason.

## cards
Q: What is a monolith?
A: A backend that is built and released as one program.
Q: Which problem do microservices mainly solve?
A: Many teams can develop and release their parts independently.
Q: What does it cost to divide a project into microservices?
A: Calls over the network can fail, transactions get difficult, and finding mistakes takes longer.
Q: What is a cold start?
A: The delay when a sleeping serverless function has to be started for the first visitor.

## check
? An interviewer asks: "Why didn't you use microservices?" What is a good answer?
+ "I work alone, and one program was easier to build, test and run" | This names a reason that fits the project.
- "I had never heard of them" | It is honest, but it wastes the chance to show that you can weigh things up.
- "They are always worse, and nobody should build anything like that any more" | For many teams, they can be right.
? What gets harder when orders and payments become two services with two databases?
+ Changing both or neither | A normal transaction reaches only one database.
- Drawing the login page | It has nothing to do with it.
- Choosing a programming language | It gets freer, because each service can use its own.

# numbers
needs: scaling

## start
In a system design interview, you often hear: "How many requests per second is that?" Nobody expects an exact number. They want to see that you can **estimate**: get to a rough size with simple assumptions.

An example. A project has 100,000 users a day. Each one opens 10 pages. That's 1,000,000 requests a day. A day has 86,400 seconds, so roughly 100,000. That gives 10 requests per second. In the evening it is more, so you calculate with three to five times as many: about 50.

And now you know something: a single server can do that easily. You don't need any of the complicated things.

## why
An estimate protects you from two mistakes. Building something huge that nobody needs, and building something small that collapses on the first day. The difference between 10 and 10,000 requests per second decides about the whole architecture. The difference between 10 and 15 decides about nothing.

## example
For a party, you don't ask "how many slices does each guest eat exactly?". You say: 20 guests, about 3 slices each, a pizza has 8, so 7 or 8 pizzas. If you are wrong by one, nobody minds. But if you order for 2 instead of 20, or for 200, it matters a lot.

## inside
A few numbers that are worth knowing by heart. Reading from the memory: about 100 nanoseconds. Reading something from an SSD: about 100 microseconds. A round trip in the same data centre: about half a millisecond. Across an ocean and back: about 150 milliseconds. So the way over the network is mostly more important than the calculation.

For storage: an entry in a table often has a few hundred bytes. A million entries with 1 kilobyte each are 1 gigabyte. That fits on any phone. A million photos with 2 megabytes each are 2 terabytes, and that is a different story. So files are the thing to look out for.

**Latency** is how long *one* request takes. **Throughput** is how many get done per second. The two aren't the same: a ship full of hard disks has an enormous throughput and terrible latency.

## fails
The most frequent mistakes: calculating with the average instead of the peak. Mixing up bits and bytes, which is a factor of 8. Being a thousand times off and not noticing, because you didn't compare the result with anything you know. So always ask at the end: can that be true?

## simpler
Calculate roughly with round numbers. It is only important whether it is ten, a thousand or a million.

## another
"How many piano tuners are there in Chicago?" is a famous question. Nobody knows the number. But you can estimate people, pianos, and tunings per year and per day. The way there is the answer, not the number.

## remember
Users × actions per day ÷ 100,000 = requests per second, roughly.
Calculate with the peak: three to five times the average.
Latency: how long one takes. Throughput: how many per second.
Always say your assumptions out loud.

## cards
Q: How do you begin an estimate in an interview?
A: With your assumptions, said aloud: how many people, how many actions each, and how much of it at the busiest time.
Q: How do you get from users per day to requests per second?
A: Users × requests per person, divided by about 100,000 seconds a day. Then multiply by 3 to 5 for the peak.
Q: What is the difference between latency and throughput?
A: Latency is how long one request takes. Throughput is how many are done per second.
Q: How much storage do a million entries with 1 kilobyte each need?
A: About 1 gigabyte.
Q: Why do you calculate with the peak and not the average?
A: The project has to hold when most people are there at once.

## check
? 1,000,000 users open 10 pages a day each. How many requests per second is that on average?
+ About 100 | 10,000,000 divided by about 100,000 seconds.
- About 10,000 | That would be a hundred times as many.
- About 1 | That would be 100,000 requests a day.
? What do interviewers want to see most in an estimate?
+ Your way with clear assumptions | The exact number doesn't matter.
- The exact number, without rounding | Nobody knows it.
- That you use a calculator | Round numbers are easier in your head.

# watching
needs: errors, parts

## start
Your project is online. How do you find out that something is broken? If the answer is "somebody writes me a mail", you are too late. **Monitoring** means that the project reports on itself.

There are three kinds of information. **Logs** are a diary: "10:42, order 88 could not be saved, reason: ...". **Metrics** are numbers over time: how many requests, how many errors, how long they take. **Traces** follow one single request through all parts and show where the time was spent.

The simplest form is a **health check**: an address such as `/health` that answers "I'm fine". Another program asks it every minute and sounds the alarm if nothing comes back.

## why
On your laptop, you see everything. On a server somewhere else, you see nothing. Without logs, an error that happens to one person in a thousand can't be found, because you can't make it happen yourself. And you want to notice that it is getting slower *before* it stands still.

## example
The dashboard of a car shows speed, fuel and temperature: metrics. The logbook in which each trip is written down is the logs. And the red light is the alarm: it doesn't come on all the time, only when you have to do something.

If a lamp blinks on every trip, nobody looks at it any more after a week. It is the same with alarms: one that sounds at night without a reason will be ignored in the night when it counts.

## inside
Don't look at the average of the response times. If 99 requests take 100 milliseconds and one takes 10 seconds, the average is about 200 milliseconds and looks fine. That's why people use percentiles. **p95** = 800 ms means: 95 of 100 requests were at least that fast, and 5 were slower.

A good log line can be searched: with the time, the kind, and the number of the request. If the same number goes through all parts, you can put a story together from it.

No passwords, tokens or credit card numbers belong in logs. They are often read by more people than the database is, and are kept for a long time.

A health check should check something real, for example whether the database answers. "I'm fine", said by a program whose database is gone, is of no use.

## fails
The disk is full because nobody deletes old logs, and then the whole project stops because of the logs. Or there are a thousand messages per minute, and the important one is lost in them. Or the monitoring runs on the same server as the project, and both go down together.

## simpler
Let your project tell you how it is, instead of waiting for complaints.

## another
In hospital, a device shows the pulse. A nurse doesn't stand next to each bed all night long. The device calls when the value leaves a certain range. And in the file stands what happened before.

## remember
Logs say what happened, metrics say how much and how fast, traces say where.
p95 says more than the average.
A health check should also ask the important parts, such as the database.
No secrets in logs.

## cards
Q: What is the difference between logs and metrics?
A: Logs describe single events. Metrics are numbers over time, such as errors per minute.
Q: What does p95 = 300 ms mean?
A: 95 of 100 requests took at most 300 milliseconds.
Q: Why is the average misleading?
A: A few very slow requests disappear in it, although real people wait for them.
Q: What is a health check?
A: An address that tells other programs whether the project is working.

## check
? The average is 120 ms, but some visitors complain. What do you look at?
+ p95 or p99 | They show how long the slowest requests take.
- The average again | It hides exactly these cases.
- The number of visitors only | It doesn't tell you how long they wait.
? What must not get into a log?
+ Passwords and tokens | Many people and programs can read logs.
- The time and the address | Without it, a log is almost worthless.
- The kind of error | That's what it is there for.
