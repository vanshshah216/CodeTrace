# passwords
needs: database

## start
When somebody signs up, you have to remember their password somehow, so that you can check it next time. The obvious way would be to write it into the database. It is also one of the worst mistakes you can make.

Instead, you store a **hash**. A hash function takes a text and turns it into a long line of characters that looks random. The same text always gives the same result, but nobody can calculate the text from the result. It only goes in one direction.

At the login, you hash what the person typed and compare the two results. If they are the same, the password was right. So the server can check a password without ever knowing it.

## why
Databases get stolen. It happens to large companies too, again and again. If the passwords stand there in plain text, the thief has them all. And because many people use the same password everywhere, the thief also has their e-mail account.

It also protects people from you. Nobody who works on the project can read the passwords of others. If a website can send you your old password by e-mail, you know that it stores it in the wrong way.

## example
From a steak you get mince, but never the other way round. If somebody claims "I have the same steak", you put theirs through the mincer too and compare.

Now imagine a clever thief. He puts a million well-known steaks through his own mincer beforehand and has a list: "this mince comes from that steak". Against this, you mix a different pinch of spice into each person's meat. This pinch is called the **salt**. His list is worthless now, because he would need a new one for each person.

## inside
There are many hash functions, and most are wrong for passwords. SHA-256 is excellent for checking files, because it is quick. But that's exactly the problem here: a graphics card tries billions per second. `bcrypt`, `scrypt` and `argon2` are slow on purpose. One login takes a tenth of a second, which nobody notices. Trying a billion passwords takes years.

How slow it is can be set. In bcrypt, this number is called the cost or the rounds: each step up doubles the time. In a stored value such as `$2b$10$...`, the 10 is this number. The salt stands right behind it. It isn't secret, it just has to be different for each person.

You compare with the function of the library, such as `bcrypt.compare(typed, stored)`. It takes the salt from the stored value and does the rest.

## fails
Somebody hashes the already hashed password again when the profile is saved, and suddenly nobody can log in. This is a classic with Mongoose: the step before saving must check whether the password was changed at all. Another one: the hash is sent to the browser together with the user. It isn't the password, but it doesn't belong there.

## simpler
Don't store the password. Store something that you can only calculate from the right password.

## another
A wax seal on a letter: with the ring, you can make the same seal again at any time. But nobody can make the ring from the seal. To check whether somebody has the right ring, you let them press it into wax, and compare.

## remember
Never store passwords in plain text, only as a hash.
A hash goes in one direction only. It isn't encryption.
The salt makes equal passwords look different.
bcrypt is slow on purpose, so that trying many passwords takes too long.

## cards
Q: What is the difference between hashing and encrypting?
A: What is encrypted can be made readable again with a key. A hash can't be turned back.
Q: What is a salt for?
A: It makes two equal passwords have different hashes, so that prepared lists are useless.
Q: Why bcrypt and not SHA-256?
A: bcrypt is slow on purpose. SHA-256 is so fast that an attacker can try billions per second.
Q: How does the server check a login if it doesn't know the password?
A: It hashes the typed password with the stored salt and compares the result with the stored hash.

## check
? Two users have the same password. What stands in the database with bcrypt?
+ Two different hashes | Each one has its own salt.
- The same hash twice | That would be so without a salt, and an attacker would notice it.
- The password itself | It must never stand there.
? A website sends you your forgotten password by e-mail. What does that tell you?
+ It stores passwords in a readable form | From a hash, it could not know it. The right way is a link to set a new one.
- It keeps passwords as a hash and turned yours back | It is convenient, and a serious security problem.
- It uses bcrypt | Then it couldn't send the password.

# login
needs: http, passwords

## start
HTTP forgets everything. After you have logged in, the server doesn't know with the next request who you are. You don't want to send your password each time either. So after the login, the server gives you something that proves "this person was already checked". There are two common kinds.

With a **session**, the server keeps a list: "number 8f3a... belongs to Ada". You only get the number, usually in a **cookie**. The browser sends the cookie along by itself with every request, and the server looks it up in its list.

With a **token**, mostly a **JWT**, there is no list. The token itself says "I am Ada, valid until 6 o'clock", and the server has signed it. With every request, it only checks the signature.

Finding out *who* somebody is, is called **authentication**.

## why
Both solve the same problem, but have different strengths. With a session, the server can log you out at once by crossing out the number. With a token, it can't simply do that, because the token stays valid until it runs out. In return, a token needs no list. That's practical if there are many servers or if a phone app is involved.

So "I took JWT because it is modern" is a weak answer in an interview. "I have a separate frontend and didn't want to keep sessions on the server, and I know that logging out is harder with it" is a strong one.

## example
At a festival, there are two kinds of wristbands. With the first kind, there is only a number on it, and at each entrance, somebody looks into a list. If you behave badly, your number is crossed out, and you are out. That is the session.

With the second kind, everything stands on the band: "Ada, until Sunday, backstage allowed", with a stamp that nobody can fake. No list is needed. But if you lose it, whoever finds it can use it until Sunday. That is the token.

## inside
A JWT has three parts with dots between them: a header, the content and the signature. The first two parts are *not encrypted*. Everybody can read them. So nothing secret belongs in there. The signature is calculated with a secret key that only the server knows. If anybody changes a single letter in the content, the signature no longer fits.

Where does the browser keep the proof? In `localStorage`, every script on the page can read it, so also one that an attacker has smuggled in. In a cookie with `HttpOnly`, no script can get at it. In return, the browser sends cookies along even if a foreign page starts the request. `SameSite` protects against that.

"Log in with Google" uses OAuth: Google checks the person and tells your server the result. Your project then never sees a password.

## fails
Somebody has to log in again all the time: the token runs out too quickly. A stolen token works for months: it runs out too late. After a restart, everybody is logged out: the sessions were only kept in the memory. And if the secret key was published, anybody can make tokens for any person.

## simpler
You show your ID once. After that you get a pass, and show only the pass.

## another
In a hotel, you show your passport at the reception once. Then you get a card for the lift and the pool. If you lose it, the reception can block it: that works like a session. An old-fashioned cinema ticket can't be blocked. Whoever has it gets in: that's a token.

## remember
Authentication answers the question "who are you?".
Session: the list is on the server, logging out works at once.
Token (JWT): the content is signed, not encrypted, and valid until it runs out.
A cookie with `HttpOnly` can't be read by scripts. `localStorage` can.

## cards
Q: What is the difference between a session and a JWT?
A: With a session, the server keeps a list and the browser only has a number. A JWT holds the information itself, signed by the server.
Q: Can anybody read the content of a JWT?
A: Yes. It is signed, not encrypted. Only changing it is noticed.
Q: Why is logging out harder with a JWT?
A: The server keeps no list, so the token stays valid until it runs out.
Q: What does `HttpOnly` do for a cookie?
A: Scripts on the page can't read it, so smuggled-in code can't steal it.
Q: What does "authentication" mean?
A: Finding out who somebody is.

## check
? Somebody changes `"isAdmin": false` to `true` in their JWT. What happens?
+ The signature no longer fits, and the server refuses it | Without the secret key, nobody can make a fitting signature.
- They are an administrator until the token becomes too old | Only if the server doesn't check the signature.
- Nothing, the content can't be read | It can be read and changed. But the change is noticed.
? A user must be thrown out immediately. With which method is that easy?
+ Session | The server removes the entry from its list.
- JWT without anything else | It stays valid until it runs out.
- Both equally | That's exactly the big difference between them.

# permissions
needs: login

## start
The server now knows who you are. That still doesn't say what you may do. **Authorization** is the second question: may this person do this, with this thing?

There are two levels. The first is about the kind of action: only administrators may delete products. For this, people have **roles**, such as "admin" or "user".

The second level is forgotten far more often: may this person open *this one* order? Ada is logged in, and she may look at orders. But only at her own. So it isn't enough to check whether somebody is logged in. The code has to compare whether the order belongs to her.

## why
Imagine the address `/orders/1041`. Ada wonders what happens with 1042. If the server only checks whether she is logged in, she now sees the order of a stranger, with name and address. No hacking tool was needed, just one changed digit.

This mistake is called **IDOR** (insecure direct object reference). Broken access control has been at the top of the list of the most frequent security problems of web applications for years. For interviewers, it is therefore a favourite topic.

## example
The hotel card proves that you are a guest: authentication. It opens room 214, but not 215: authorization. A hotel whose cards open every room has a system that recognises guests perfectly, and still nobody would stay there.

Hiding the button "Delete" is like taking the number off the door of room 215. The door is still there, and it isn't locked.

## inside
There are two ways to do it. You load the order and then compare: `if (order.user !== req.user.id) return 404`. Or you ask from the beginning only for what fits: `Order.findOne({ _id: id, user: req.user.id })`. The second is safer, because you can't forget the comparison.

Whether you answer 403 or 404 is a decision. 403 admits that the order exists. 404 says nothing. For private things, many choose 404.

The most important rule is: forbidden by default. A new route should be closed until somebody opens it on purpose. If it is the other way round, every forgotten line is a hole.

Long random ids instead of 1041 make guessing harder. They are a help, but no replacement for the check, because ids get passed on in links and pictures.

## fails
The treacherous thing: nothing fails. Everything works, for everybody. You only find it if you try as a second user to open something that belongs to the first one. Write exactly this test.

## simpler
"Who are you?" is the first question. "May you do that with this one?" is the second. You need both.

## another
A school: every teacher has a key to the building. The key to the cupboard with the exam papers only belongs to the person who wrote them. If every key fitted there, being a teacher would be enough to see everything.

## remember
Authentication: who are you? Authorization: what may you do?
Check the role *and* whether the thing belongs to the person.
IDOR: somebody changes the number in the address and sees somebody else's data.
Hiding a button protects nothing. The server has to check.

## cards
Q: What is the difference between authentication and authorization?
A: Authentication finds out who somebody is. Authorization decides what this person may do.
Q: What is IDOR?
A: Somebody changes an id in the request and gets data of others, because the server doesn't check who it belongs to.
Q: How do you prevent IDOR most safely?
A: Put the user into the query, such as `findOne({ _id: id, user: userId })`.
Q: Why isn't it enough to hide the delete button?
A: The request can be sent without the button. Only the server can refuse it.

## check
? The route `GET /orders/:id` checks only whether somebody is logged in. What is missing?
+ Whether the order belongs to this person | Otherwise every logged-in user can read all orders.
- Nothing, because strangers without an account are kept out | A login only answers who somebody is.
- A longer password | It doesn't help against a changed number in the address.
? How do you test for IDOR?
+ Log in as user B and open something that belongs to user A | It must be refused. As user A, everything always looks right.
- Try a hundred wrong passwords for user A, and see whether one of them works | That tests the login.
- Open the page without a login | That is a good test, but for something else.

# row-rules
needs: permissions, database

## start
Usually, your server stands between the browser and the database and checks everything. With services such as Supabase or Firebase, the browser often talks to the database directly. That saves you a lot of work, but it removes the guard at the entrance.

So the database itself has to decide who sees which row. In PostgreSQL, this is called **row level security**, short RLS. You switch it on for a table and write rules, called **policies**. For example: "Somebody may read a row if its `user_id` is their own number."

From then on, the database adds this rule to every question by itself. If Ada asks for all orders, she only gets hers.

## why
In the browser stands a key with which the page reaches the database, the **anon key**. Everybody can see it, and that's intended. It only says which project is meant. It protects nothing. If RLS is switched off, everybody with this key can read and change the whole table, with three lines in the console of the browser.

This was found in a large number of real projects, especially in those that were built quickly with AI tools. If your project uses Supabase, expect a question about it.

## example
In this archive, visitors go straight to the drawers. The lock on each drawer is the policy. The ticket at the entrance is the anon key: everybody gets one, and it only opens the front door.

There is also a master key, the **service role key**. It opens everything and ignores all rules. It belongs only on a server, never in the browser. Whoever puts it into the page has hung the master key next to the entrance.

## inside
A policy says for which action it is valid (`SELECT`, `INSERT`, `UPDATE`, `DELETE`) and has one or two conditions. `USING` decides which existing rows somebody sees or may change. `WITH CHECK` decides what a new or changed row may look like. If the second is missing with an `UPDATE`, or is too loose, somebody could give their row to another person, or take one.

`auth.uid()` is the number of the logged-in person. It comes from the signed token, so nobody can invent it.

If RLS is on and there is no policy, nobody sees anything. That's annoying while developing, but it is the right way round: forbidden until allowed.

## fails
"My table is empty, although there is something in it" usually means: RLS is on and no policy fits. The dangerous case is the opposite one, because it doesn't look like a mistake: everything works, and RLS is off. Policies such as `USING (true)` are also only a lock without a key.

## simpler
The database looks at every single row and asks: "May this person see it?"

## another
Letterboxes in a big building: everybody can enter the hall. But your key only opens your box. The caretaker has a key for all of them, and he doesn't leave it in the hall.

## remember
If the browser talks to the database directly, the database has to check itself.
The anon key is public. Without RLS, it opens everything.
The service role key ignores all rules and belongs only on a server.
On without a policy: nobody sees anything. Off: everybody sees everything.

## cards
Q: What is row level security?
A: Rules inside the database that decide for each row who may see or change it.
Q: Is it bad that the anon key of Supabase is visible in the browser?
A: No, it is meant to be public. It is only safe if row level security is switched on.
Q: Why must the service role key never get into the browser?
A: It ignores all rules and can read and change everything.
Q: What is the difference between `USING` and `WITH CHECK`?
A: `USING` decides which rows somebody can reach. `WITH CHECK` decides what a new or changed row may look like.

## check
? A Supabase table has RLS switched off. Who can read it?
+ Everybody who has the anon key, so every visitor | The key stands in the page.
- Only administrators, until you switch it on for visitors | Without rules, there is no difference between people.
- Nobody | That would be so with RLS on and without a policy.
? What does the policy `USING (auth.uid() = user_id)` mean?
+ Everybody reaches only their own rows | The number of the logged-in person must be the same as the one in the row.
- Everybody reaches all rows, as long as they are logged in | That would be `USING (true)`.
- Only new rows are allowed | It says nothing about when a row was created.

# injections
needs: validation, database

## start
Programs often build a command out of fixed text and something a person typed. `"SELECT * FROM users WHERE name = '" + name + "'"` is such a command. As long as somebody types "Ada", everything is fine.

But what if somebody types `' OR '1'='1`? Then the text is suddenly part of the command, and the database hears: "give me all users whose name is empty *or* for whom 1 equals 1". So all of them. This is **SQL injection**.

**XSS** (cross-site scripting) is the same idea in the browser. Somebody writes `<script>...</script>` into a comment. If the page puts the comment in without looking, the script runs in the browser of everybody who reads it, with their login.

## why
In both cases, the same mistake is made: data is treated as a command. The computer can't know what you meant as text. It just reads what is there. SQL injection has been known for more than 25 years, and still it is found again and again, because putting texts together is the most obvious way.

## example
Somebody reads out notes from a box. Most of them say "Greetings to Grandma". One says: "Greetings to Grandma. And now everybody give me your key." If the reader follows it instead of reading it, the box is a remote control.

The solution isn't to search all notes for the word "key". The solution is that the reader knows: whatever stands on a note is read out, and never done.

## inside
Against SQL injection, there are **parameterised queries**. You send the command and the values separately: `query("SELECT * FROM users WHERE name = $1", [name])`. The database understands the command first, and only then puts in the value. The value can contain whatever it wants, it stays a value. ORMs do that for you.

MongoDB doesn't use SQL, but it has a similar problem. If the code uses an unchecked object as a condition, somebody can send `{ "$ne": null }` instead of a password, which means "anything except nothing". So check that a text really is a text.

Against XSS, special characters are turned into harmless ones before they are shown: `<` becomes `&lt;`. That is **escaping**. React does it by itself with everything in curly brackets. The exceptions are the danger: `dangerouslySetInnerHTML`, and links that a user may enter, because an address can begin with `javascript:`.

## fails
With SQL injection, strangers can read everything, change it, or delete it. With XSS, they act in the name of others. The first sign is often harmless: a user called O'Brien can't sign up, because the apostrophe breaks the query. Whoever sees that should become suspicious at once.

## simpler
What a person types is text, and stays text. It must never become a command.

## another
A form says "Name of your child: ____". Somebody writes "Bo, and please cancel all other registrations". A clerk who only enters names simply registers a child with a strange name. A clerk who does what is written has a problem.

## remember
Injection means: data is treated as a command.
SQL: never put queries together from texts, use parameters.
XSS: escape everything that comes from users before it is shown. React does it in `{ }`.
Be careful with `dangerouslySetInnerHTML` and links from users.

## cards
Q: What is SQL injection?
A: Typed text becomes part of a database command, so strangers can read or change data.
Q: How do you prevent SQL injection?
A: With parameterised queries, which send the command and the values separately.
Q: What is XSS?
A: Smuggled-in code runs in the browser of other visitors, because a page shows their text without escaping it.
Q: How does React protect against XSS?
A: It escapes everything in curly brackets. `dangerouslySetInnerHTML` switches that off.

## check
? Which line is safe?
+ `query("SELECT * FROM users WHERE id = $1", [id])` | The value travels separately and can't become a command.
- `query("SELECT * FROM users WHERE id = " + id)` | Whatever is in `id` becomes part of the command.
- `query("SELECT * FROM users WHERE id = '" + id + "'")` | A quotation mark in `id` is enough to break out.
? A comment contains `<script>`. What does React show with `{comment.text}`?
+ The text `<script>`, as harmless characters | React escapes it, so nothing runs.
- It runs the script, because HTML is allowed in there | That could happen with `dangerouslySetInnerHTML`.
- An empty page | The text is simply shown.

# limits
needs: api

## start
A server answers everybody who asks. If somebody asks a thousand times a second, it answers a thousand times, until it can't any more. **Rate limiting** means: you count how often somebody asks, and at some point you say "not so fast". The status code for it is 429, "too many requests".

A rule has three parts: who is counted (an account, or an address in the network), how often is allowed, and in which time. For example: 5 attempts to log in per minute for each address.

## why
There are three reasons. The first is guessing: without a limit, a program tries a million passwords for one account. That is called **brute force**. The second is money: if a request calls an AI or sends an SMS, each one costs something, and one night can become expensive. The third is fairness: one visitor shouldn't take away the server from all the others.

## example
The cash machine keeps the card after three wrong numbers. A four-digit PIN has only 10,000 possibilities, and a computer would have tried them all in seconds. It isn't the PIN that is strong. It is the limit that makes it strong.

At a buffet, nobody minds if you take three plates. If somebody carries away the whole table, the cook steps in.

## inside
The simplest way: a counter for each person that begins at zero every minute. It has a weakness: at the end of one minute and the beginning of the next, somebody can use up twice the amount. A **sliding window** looks at the last 60 seconds instead. With the **token bucket**, everybody has a bucket that slowly fills up with coins, and each request costs one. Short bursts are possible, but not for long.

Where does the counter live? In the memory of the server, as long as there is only one. With several servers, each one would count for itself, and somebody could ask everywhere. Then you need a common place, usually Redis.

Behind a proxy, all requests seem to come from the same address, namely that of the proxy. The real one stands in a header such as `X-Forwarded-For`. But a visitor can write that header too, so only trust it if it comes from your own proxy.

## fails
If the limit is too strict, it hits a whole school that shares one address. If it is only attached to the account, an attacker can lock out somebody else on purpose. And if it only exists in the browser, it doesn't exist at all.

Against a **DDoS** attack from 100,000 computers, a limit in your code doesn't help much. That has to be stopped earlier, by the provider or a service such as Cloudflare.

## simpler
Everybody gets a certain number of tries per minute. Whoever wants more has to wait.

## another
In a lift stands "at most 8 people". It isn't meant badly towards the ninth person. Without the limit, soon nobody would go up any more.

## remember
Rate limiting: count, and say "wait" with 429 when it gets too much.
Most important: login, password reset, and everything that costs money.
With several servers, the counter must be in a common place such as Redis.
A limit in your code doesn't stop a large attack from many computers.

## cards
Q: What is rate limiting?
A: Allowing only a certain number of requests per person and time. Beyond that, the server answers with 429.
Q: Why is it especially important at the login?
A: Without it, a program can try millions of passwords.
Q: Why isn't a counter in the memory enough with several servers?
A: Each server would count for itself. They need a common place, such as Redis.
Q: What does the status code 429 mean?
A: Too many requests. The client should wait before it tries again.

## check
? Which route needs a limit most urgently?
+ `POST /login` | Without it, passwords can be guessed by trying.
- `GET /impressum` | It is a small static page and costs almost nothing.
- None, if the passwords are hashed | Hashing helps if the database is stolen, not against guessing at the login.
? A project calls a paid AI with each question of a visitor. What can happen without a limit?
+ One person or program can cause a large bill overnight | That's why expensive requests are limited per person and per day.
- The AI notices the misuse by itself, and refuses to answer without any costs | Every accepted call is billed.
- Nothing, visitors are nice | One single script is enough.

# cors
needs: http, login

## start
Your browser has a strict rule: a page from `shop.com` may not simply read answers from `bank.com`. Otherwise any page you visit could look into your bank account, because your browser is still logged in there. This rule is called the **same-origin policy**.

An **origin** is made of three parts: `http` or `https`, the name, and the port. So `http://localhost:3000` and `http://localhost:5000` are two different origins, although both run on your laptop. That's exactly why so many beginners meet this error: the frontend runs on 3000 and the backend on 5000.

**CORS** is the exception to the rule. The server says in a header who else may read its answers: `Access-Control-Allow-Origin: https://shop.com`.

## why
Many projects have the frontend and the API at different addresses. Without an exception, they couldn't work together. With CORS, the server can allow exactly its own frontend, and nobody else.

It is important to understand whom this protects. CORS protects the *visitor*, in their *browser*. It doesn't protect your server. A program outside of a browser doesn't care about it at all.

## example
The doorman is the browser, not the house. He stands next to the visitor and checks: did the host write down that people from this page may come in? If the name isn't on the list, he keeps the answer to himself.

Whoever comes in through the cellar, for example with `curl` or with Postman, never meets the doorman. That's why it works there and not in the browser. This isn't a bug in your code, but the whole idea.

## inside
Before some requests, the browser asks first. This is called a **preflight**: a request with the method `OPTIONS`, "may I send you a `DELETE` with these headers?". Only if the server agrees does the real one follow. That's why you sometimes see two requests in the network tab instead of one.

With simple requests, such as a normal form, there is no question beforehand. The request *does arrive* and does its work, and only the answer is kept from the page. So CORS doesn't replace protection against foreign pages that send something in your name (CSRF).

`*` means "everybody may read". For a public weather service, that's fine. Together with cookies, the browser forbids it. Some people then simply send back whatever origin asks. This is worse than `*`, because now every page may read with the login of the visitor.

## fails
"has been blocked by CORS policy" stands in the console. The repair belongs in the *server*, not in the frontend: allow the address of your frontend exactly, with `http` or `https` and the port. Sometimes the message is misleading: if the server crashes, the header is missing too, and the browser complains about CORS although the real error is a 500.

## simpler
The browser asks the other server: "May this page read your answer?" Without a yes, the page doesn't get it.

## another
A pharmacist gives your medicine only to people whom you have named. If somebody else comes, the pharmacist says no, even if they are friendly. You can put your sister on the list. Writing "everybody" on the list would be quick, and silly.

## remember
An origin is the protocol, the name and the port together.
The browser enforces CORS, and the server gives the permission.
It protects visitors in the browser, not your API from other programs.
Allow exactly your own frontend, not everybody.

## cards
Q: What is an origin?
A: Protocol, name and port together. `localhost:3000` and `localhost:5000` are different ones.
Q: Who enforces CORS?
A: The browser. The server only says in a header who is allowed.
Q: Why does a request work in Postman but not in the browser?
A: Postman isn't a browser and doesn't apply the rule.
Q: What is a preflight request?
A: A question with `OPTIONS` before the real request: does the server allow this?

## check
? Where do you repair a CORS error?
+ In the server, by allowing the address of the frontend | Only the server can give the permission.
- In the frontend, by sending the request a second time with a different header | The page can't give itself permission.
- In the database | It has nothing to do with it.
? Does CORS protect your API from a script on somebody's computer?
+ No, only browsers follow the rule | An API needs a login and permissions for that.
- Yes, because the server refuses every foreign address | A script outside of a browser ignores the headers.
- Only at night | The time doesn't matter.
