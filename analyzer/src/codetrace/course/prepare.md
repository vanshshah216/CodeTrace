# tell-me
category: introduction
level: 1
prompt: Tell me about your project.
concepts: your-project

## asks
This isn't a question about technology. They want to hear whether you can explain something clearly, and they look for a point where they can ask further. Everything that you mention now can become the next question.

## explain
Go from the outside to the inside: first the problem and the people, then what they can do, then in one sentence how it is built. Stop after about half a minute. If you go on, you decide what is interesting. If you stop, the interviewer decides, and then they listen better.

## answer
{introduction}
{problem}
{users}
People can {features}.
Technically, it is built with {technologies}.

## follow
Q: What was the reason to build it?
A: Tell the small true story: who had the problem, and when you noticed it. If it was a task from a course, say so, and say what you decided yourself.
Q: How long did it take, and who worked on it?
A: Give honest numbers. Say what you did yourself, and what others did.
Q: What are you most satisfied with?
A: Choose one feature that you can explain down to the last function, because that is where the conversation goes now.

## mistakes
Beginning with the list of technologies.
Talking for three minutes without a break.

# plain
category: introduction
level: 1
prompt: Explain your project to somebody who can't program.
concepts: your-project, your-example

## asks
At work, you often talk to customers and managers. The interviewer checks whether you can leave the technical words out, and still say something true.

## explain
Use a person and a goal: "Imagine you want to …". Then tell what this person sees and does. Leave out every word that your grandparents wouldn't know: no server, no API, no database. If you need one of them, replace it with a picture, for example "a shared notebook that everybody sees at once".

## answer
{problem}
Imagine that you open the page. You can {features}.
{kept}

## follow
Q: And what happens in the background when I click?
A: "The page sends a message to a computer on the internet. It checks whether that is allowed, writes it down, and answers. Then the page shows the result." This is still free of technical words, and completely right.
Q: Why should I use this and not a simple list on paper?
A: Name one thing that paper can't do: several people see it at the same time, it calculates by itself, or it can be searched.

## mistakes
Replacing one technical word by another one.
Sounding as if the listener were stupid. They only know other things than you.

# my-part
category: introduction
level: 2
prompt: What exactly did you do yourself?
concepts: your-files

## asks
Many projects are made by a team, or begin with a template or a course. They want to know what they can ask you about, and whether you are honest.

## explain
Divide it into three parts: what you wrote yourself, what came from others, and what you changed about it. A template or the help of an AI is no problem. It becomes one if you claim something else, because the next question is about a detail.

## answer
{part}
What I know best is {main_feature}, so I can go into detail there.

## follow
Q: How did you divide the work?
A: Say who decided what, and how you brought the parts together, for example with branches in Git. If you worked alone, say in which order you built it.
Q: Did you use an AI for the code?
A: "Yes, for … I read everything, and changed … because …" Name a place where its suggestion was wrong. That proves that you read it.

## mistakes
Saying "we" all the time, so that nobody knows what you did.
Hiding a template. It can be seen in the code within a minute.

# problem
category: problem
level: 1
prompt: Which problem does your project solve?
concepts: your-project

## asks
Do you think about the people first, or only about the code? Companies pay for solved problems, not for programs.

## explain
A good problem has a person, a situation and a disadvantage: "When a flat is shared, somebody always pays more than the others, and nobody dares to say it." Say it as concretely as this. Then say how the project removes the disadvantage. You don't need numbers. If you have some, say where they come from.

## answer
{problem}
{users}
With the project, they can {features}.

## follow
Q: How do you know that people have this problem?
A: Tell what you saw or whom you asked. "I had it myself, and so did two friends" is a fair answer.
Q: What did people do before?
A: Name the old way, such as paper, a chat or a spreadsheet, and its largest disadvantage.
Q: Are there other solutions already?
A: There nearly always are. Name one, and say what is different about yours. "I wanted to learn how it works inside" is also honest.

## mistakes
"It makes life easier." Whose life, and which part of it?
Inventing numbers such as "it saves 40 percent of the time" without having measured it.

# goals
category: problem
level: 2
prompt: What did you want to reach, and did you reach it?
concepts: your-project, your-limits

## asks
They want to see whether you can judge your own work, and whether you had a plan at all.

## explain
Name two or three goals that can be checked, for example "somebody can order without an account in less than a minute". Then go through them one by one: reached, half reached, not reached. One goal that you didn't reach makes the others believable.

## answer
{goal}
What works today: people can {features}.
{limit_sentence}
{next}

## follow
Q: How would you measure whether it is a success?
A: By something that people do, not by something that they say: how many come back after a week, or how many finish what they began.
Q: What did you leave out on purpose?
A: Name one thing, and why: "It would have doubled the work, and nobody of the first users needed it."

## mistakes
"I wanted to learn React." That is a fine reason for you, but add a goal for the people who use it.

# together
category: technology
level: 1
prompt: Which technologies did you use, and how do they work together?
concepts: your-tools

## asks
Do you know what each part is for? Many people can list names. Fewer can say who hands work to whom.

## explain
Follow the way of the data, and mention each technology at the moment when it does something. So the listener gets a picture and not a list. Leave out what you can't explain, because each name is an invitation.

## answer
{stack_story}
{languages}

## follow
Q: Which of them would you replace first today?
A: Choose the one whose price you felt most, and say what it was. "None, for this size" is fine too, if you can say why.
Q: Which one did you have to learn for this project?
A: Name it, and say what was unexpected about it.
Q: How do you keep the packages up to date?
A: "I look with `npm audit` or a similar tool for known holes, and update in small steps, so that I notice what breaks." Only say that you do it if you do.

## mistakes
Listing fifteen names in one breath.
Not knowing the difference between a library and the thing it talks to, such as Mongoose and MongoDB.

# architecture
category: architecture
level: 2
prompt: Describe the architecture of your project.
concepts: your-parts, parts, front-back

## asks
Can you see the whole from above? They want the few main parts, their jobs, and the connections. Often you may draw it.

## explain
Name the parts from the visitor to the data. Say for each one what it does, and for each connection what travels there. Then give the reason for the division: rules must stand where visitors can't change them, and the data must be in one place that everybody shares. Begin simply. Details come with the questions.

## answer
{parts_story}
{rules_place}

## follow
Q: Why doesn't the browser talk to the database directly?
A: The browser belongs to the visitor. A key for the database would be readable for everybody there. A server in between can check each request. Some services such as Supabase allow direct access, but then the rules have to stand in the database, for each row.
Q: What happens if one of the parts fails?
A: Go through them: without the server nothing new is loaded or saved, without the database nearly nothing works. Then say what a visitor sees, and what you would improve.
Q: Is this a monolith or microservices?
A: "A monolith: one program that is started and released as a whole. For one developer that is the right size, because it is easier to build, test and run."

## mistakes
Drawing every file.
Using large words such as "microservices" for something that is one program.

# click
category: architecture
level: 2
prompt: What happens from the click of a user until the result appears?
concepts: your-example, your-way, http

## asks
This is the best question to find out whether somebody understands a project from front to back. It can't be learned by heart from a book, because the answer is in your own code.

## explain
Choose one action that you know well, and tell it station by station: the page, the request, the check, the function, the database, the answer, the new screen. Name the functions. If you know what happens when a station refuses, add it. That is what makes an answer strong.

## answer
{way}

## follow
Q: What if the connection breaks after the request was sent?
A: The browser doesn't know whether it worked. For reading, it can simply ask again. For something that changes data, the server should notice a repetition, for example by a number that the browser sends along.
Q: What does the user see while they wait?
A: Say what yours shows. A good page shows that it is working, and switches the button off, so that nobody sends it twice.
Q: How would you find out which station is slow?
A: First the network view of the browser: how long did the whole request take? Then times in the log of the server, before and after the database.

## mistakes
Jumping from the click to the database, and forgetting the server in between.
Saying "then the API does it". Which function, and what does it do?

# front-structure
category: frontend
level: 1
prompt: How is the frontend of your project built up?
concepts: components, routing, state

## asks
Do you know why a page is divided into components, and where the data for them comes from?

## explain
Begin with the pages, then name components that several pages use. Say how the address decides which page is shown. Finally say where the data lives: in one component, handed down, or in a shared store.

## answer
{front}
{start_page}
{shared}

## follow
Q: When do you make a component of its own?
A: When the same thing appears twice, or when a part has a clear job and the file gets hard to read. Not for every line.
Q: How does one component get data from another one?
A: From above through props. If two that are far apart need the same, the state moves up to a common place or into a store.

## mistakes
Listing all components.
Not being able to say why there is a shared store, although you use one.

# front-data
category: frontend
level: 2
prompt: How does a page get its data, and what does it show until it arrives?
concepts: effects, waiting, state

## asks
Beginners often only think of the moment when everything is there. The interviewer wants to hear about the other three: still loading, nothing found, and something went wrong.

## explain
The page is drawn first, and the data comes later. So the component needs something to remember: the data, whether it is still loading, and whether an error happened. When the answer arrives, this state changes, and the page is drawn again.

## answer
{front_requests}
Until the answer is there, the component is drawn without data. When it arrives, the state changes, and it is drawn again.
{waiting}

## follow
Q: What if the user leaves the page before the answer is there?
A: The answer arrives for something that isn't there any more. It should be ignored or the request cancelled, otherwise old data can appear in the wrong place.
Q: How do you avoid loading the same thing again and again?
A: By keeping the answer for a while, for example with a library such as TanStack Query or SWR, and by saying when it is out of date.

## mistakes
Forgetting the case of an error. Then the page loads forever.
Saying "it is fast enough, so nobody sees it". Not everybody has your connection.

# back-structure
category: backend
level: 2
prompt: How is your server organised?
concepts: http, middleware, layers

## asks
They want to know whether you can find your way in the code, and whether checks and real work are separated.

## explain
Tell what a request meets, in order: the list of addresses, the checks that run before, the function that does the work, and the access to the data. Then say how the files are divided, for example by subject. The aim is always the same: whoever wants to change something should know where to look.

## answer
{back}
{groups}
{guards}

## follow
Q: Where would you add a new feature?
A: Name the files in order: the address, the function that answers, the data if something new is kept, and then the page.
Q: What does a middleware do?
A: It stands between the request and the function that answers. It can check something, add something, or refuse. If it refuses, the function behind it never runs.
Q: What happens to rules that several requests need?
A: They stand in one function that all of them use. Copies become different over time.

## mistakes
Only naming the framework.
Not knowing which code runs before the function that answers.

# back-input
category: backend
level: 3
prompt: How do you make sure that nobody sends nonsense to your server?
concepts: validation, middleware

## asks
A visitor can send anything, not only what your form allows. They want to hear that you know the difference between a friendly form and real protection.

## explain
The form in the browser helps people. It protects nothing, because a request can be sent without it. So the server has to check for itself: is the field there, does it have the right type, is it in the right range? And it should only take what it expects. Otherwise somebody sends `isAdmin: true` along, and it is saved.

## answer
{input}
In the browser I check to help people. On the server I check for protection, because a request can also be sent without my form.
I only take the fields that I expect, and I look up prices or roles myself.

## follow
Q: Where do you put the check?
A: At the entrance, before the real work. Then the rest of the code can rely on it.
Q: What do you answer if something is wrong?
A: Status 400 or 422, and a text that says which field is wrong. Not 500, because the server isn't broken.

## mistakes
"The form doesn't allow it."
Saying that you check everything, if your code doesn't. Say what is missing, and how you would add it.

# data-model
category: database
level: 2
prompt: Which data do you store, and how does it belong together?
concepts: your-data, models, relations

## asks
Whoever understands the data understands the project. They also check whether you thought about it, or just added fields as you needed them.

## explain
Name the kinds of data, and say for each what one entry stands for. Then the connections: who belongs to whom, one to many or many to many? Finally one decision that you made, for example why something is stored twice on purpose, or why it isn't.

## answer
{things}
{writes}
{database}

## follow
Q: What happens to the connected entries when something is deleted?
A: There are three ways: delete them too, forbid it, or keep them without an owner. Say which one yours does, and whether that is what you want.
Q: Why isn't this all in one large table?
A: Because the same fact would then stand in many rows. If it changes, one of them is forgotten, and nobody knows which one is right.
Q: How do you change the structure when there is already real data?
A: With a migration: a small program that changes the structure step by step, and that everybody runs in the same order.

## mistakes
Listing all fields.
Not knowing which side holds the connection.

# data-choice
category: database
level: 2
prompt: Why did you choose this database?
concepts: database, models

## asks
There is no single right answer. They want to hear a reason that fits the data, and one disadvantage.

## explain
Relational databases (PostgreSQL, MySQL, SQLite) are strong when things have many connections, and when several changes must happen together. Document databases (MongoDB) are strong when entries are read as a whole and differ from each other. For most student projects both would work. So the honest reason may be "I knew it", if you can add when it would be the wrong choice.

## answer
{database}
{database_reason}
{database_cost}

## follow
Q: When would you take the other kind?
A: Turn the reason around: many connections and strict rules speak for a relational one, large nested entries that are read as a whole for a document database.
Q: How do you find something quickly among a million entries?
A: With an index on the field that is searched. It works like the index of a book. The price is that each change has to update it too.

## mistakes
"NoSQL is faster." It depends on the question that you ask it.
"SQL is old." It is, and it is still the first choice of most companies.

# api
category: api
level: 2
prompt: Describe the API of your project.
concepts: http, rest, api

## asks
Do you understand it as an agreement between two programs, or only as "the thing that returns data"?

## explain
Say what it is for, name the groups, and then take one group as an example: which method for what, and what comes back. Mention what everybody has to send along, such as the proof of who they are. If something in your API isn't as the textbook says, name it yourself.

## answer
{api}
{groups}
{api_example}

## follow
Q: What is the difference between PUT, PATCH and POST?
A: POST adds something new, and twice means two entries. PUT replaces something completely, and twice is the same as once. PATCH changes a part.
Q: Which status do you send when something isn't there, and which when it isn't allowed?
A: 404 when it isn't there, 401 when I don't know who is asking, 403 when I know it but it isn't allowed.
Q: How would you change the API without breaking old apps?
A: Adding fields is harmless. For anything else, the old way has to work for a while next to the new one, for example under `/v2`.

## mistakes
Using GET for something that changes data.
Answering every error with status 200.

# login
category: security
level: 2
when: login
prompt: How does the login work in your project?
concepts: login, passwords

## asks
It is the most common security question. They want the order of events, and to hear that you know what may never be stored.

## explain
A login has two halves. First, the person proves once who they are, usually with a password. Then the server gives them something that they show with each further request, because it doesn't remember them by itself: a session or a token. In your answer, say what this something is, where the browser keeps it, and when it ends.

## answer
{login}
{passwords}
{guards}

## follow
Q: Where does the browser keep it, and what is the danger?
A: In a cookie with `HttpOnly`, scripts can't read it. In `localStorage` they can, so a single foreign script would be enough to steal it. Find out which one your project uses.
Q: How do you log somebody out?
A: With a session, the server deletes it. A signed token stays valid until it ends. That is why it should end soon, or the server needs a list of blocked ones.
Q: What if somebody steals the database?
A: The passwords are only there as slow hashes, if a library such as bcrypt is used. Simple ones can still be guessed, so people should change them.

## mistakes
Saying "the password is encrypted". It is hashed: nobody can turn it back.
Mixing up "who are you" with "are you allowed to".

# allowed
category: security
level: 3
when: access
prompt: How do you make sure that people only see and change what they may?
concepts: permissions, login

## asks
Being logged in isn't enough. The most common serious hole in student projects is that anybody can change the number in the address and see the data of somebody else.

## explain
There are three questions: is somebody logged in, do they have the right role, and does this particular thing belong to them? The third one is often forgotten. The check must stand on the server, for every single request, because a hidden button protects nothing.

## answer
{guards}
{open_requests}
For things that belong to one person, the server also has to compare the owner with the person who asks.

## follow
Q: I am logged in, and change `/orders/17` to `/orders/18`. What happens?
A: Try it out before the interview, with two accounts. The right answer of the server is 403 or 404. If yours shows the order, you have found the best improvement for your project.
Q: How do you test this?
A: Log in as person B, and open something of person A. The best is an automatic test for it.

## mistakes
"The button is hidden for them."
Only checking the login.

# secrets
category: security
level: 2
when: settings
prompt: Where do you keep passwords and keys of your project?
concepts: settings

## asks
A key in the code is one of the most common mistakes, and it can cost real money.

## explain
What is secret doesn't belong in the code, because the code is copied, shared and stays in the history of Git forever. It comes from outside, as a setting of the computer on which the program runs. In the project there is only a list of the names, without the values.

## answer
{secrets}
The values aren't part of the code. If one were published by mistake, I would replace it at once, because it stays visible in the history.

## follow
Q: Can the browser know a secret?
A: No. Everything that is sent to the browser can be read by the visitor. If a key has to be used, the server does it.
Q: What happens if a setting is missing?
A: The best is that the program doesn't start, and says which one is missing. Find out what yours does.

## mistakes
"I deleted the key in the next commit."
Showing a real key while you share your screen.

# failure
category: errors
level: 2
prompt: What happens in your project when something goes wrong?
concepts: your-failures, errors

## asks
Everybody tests the good case. They want to see whether you thought about the others as well.

## explain
Divide it into two groups. If the person made a mistake, they should learn what to do about it. If your server has a problem, they should only learn that it didn't work, and you should find the details in the log. Then name one place in your code where you can see it.

## answer
{refusal}
{parts_fail}
Visitors should get a short message that helps them, and the details belong into the log.

## follow
Q: The database is unreachable. What does a visitor see?
A: Try it out: stop the database, and open a page. A clear message is good, an endless loading sign isn't.
Q: How would you notice that something is broken before a user tells you?
A: With logs that are collected, an address that says whether the server is alive, and a message to me when errors become more frequent.

## mistakes
"That can't happen."
`catch` with nothing in it. The error is gone, but the problem isn't.

# debug
category: errors
level: 1
prompt: How do you search for a bug?
concepts: your-failures, tests

## asks
Do you have a method, or do you try things until it works? You can answer this well even with little experience.

## explain
The order matters more than the tools. Make it happen again, read the complete message, find the last point at which everything was still right, change one thing, check. In the end, make sure that it can't come back unnoticed. Then give a real example from your project.

## answer
First I try to make it happen again, because I can't repair what I can't see.
Then I read the whole message, and look for the first line that belongs to my own code.
I check step by step where the values are still right, and so I come closer to the place.
I change only one thing at a time. When it works, I make sure that I understand why.
{hardest}

## follow
Q: It only happens on the server, not on your computer. What now?
A: Compare what is different: settings, versions, data. And read the log of the server, because the message is there.
Q: What if you can't find it?
A: Explain it aloud to somebody. Often you notice it yourself while you speak. Otherwise ask, with what you have already tried.

## mistakes
"I use console.log." That is fine, but it is a tool and not a method.

# hardest
category: challenges
level: 2
prompt: What was the biggest challenge, and how did you solve it?
concepts: your-challenge

## asks
They want to see you think when you are stuck. The size of the problem doesn't matter, the search does.

## explain
Tell it in five sentences: what you wanted, what went wrong, how you searched, what you changed, what you learned. The third part is the most important one. Say also what you suspected wrongly at first. That makes the story true, and shows how you work.

## answer
{hardest}

## follow
Q: How did you find the reason?
A: Name the moment at which you understood it, and what brought you there: a message, a test, a comparison.
Q: How do you know that it is really solved?
A: "I can make the old error happen on purpose, and now it doesn't come any more." A test for it is even better.
Q: What would you do differently next time?
A: One concrete habit, for example "I ask myself at once what happens if two people do it at the same time".

## mistakes
"There weren't any."
Telling a story that you have only read. The second question will show it.

# learned
category: challenges
level: 1
prompt: What did you learn from this project?
concepts: your-challenge, your-decisions

## asks
They look for people who get better. A technical point and a personal one are the best mixture.

## explain
"I learned React" is too short. Say which misunderstanding you had before, and what you know now. For example: "I thought that a check in the form was enough. Then I sent a request without the form."

## answer
{learned}
If I began again today, I would think about the data first, and only then about the pages.

## follow
Q: What would you do differently today?
A: One thing that you can explain, with the reason. Not "everything".
Q: How did you learn it?
A: Name the way: documentation, trying it out, a course, asking somebody. Several of them are normal.

## mistakes
Only naming technologies.
Something that you can't explain when they ask further.

# slow
category: performance
level: 3
prompt: Where would your project get slow first?
concepts: your-limits, indexes, pages, cache

## asks
They want to hear that you know what grows, and that you would measure before you change something.

## explain
Ask what gets more with each person or each entry: queries, lists, pictures. Usually it is the database, because everything comes together there. Then name the simplest repair first. A cache or more servers come at the end, because they bring new problems.

## answer
{tight}
{tight_better}
Before I change anything, I would measure where the time is lost.

## follow
Q: How do you measure it?
A: In the browser, the network view shows how long a request takes. In the database, `EXPLAIN` shows whether an index is used. In the server, times go into the log.
Q: Why not put a cache in front of it?
A: It helps when the same thing is read often and may be a bit old. But then I have to decide when it is out of date, and I would hide a slow query instead of repairing it.

## mistakes
"I would buy a bigger server."
Naming tools without saying what is slow.

# hundred
category: performance
level: 3
prompt: Your project suddenly has a hundred times as many users. What do you do?
concepts: scaling, numbers, your-parts

## asks
It is a thought experiment. Nobody expects that you have done it. They want to follow your thinking, step by step.

## explain
Begin with a rough number: how many requests per second would that be? Then go through the parts: which one is full first, and what is the simplest help? Usually the order is: better queries and indexes, then a cache for what is read often, then several copies of the server, then copies of the database.

## answer
I would first estimate how many requests per second that means, and measure which part is full first.
{grows_database}
{grows_server}
{tight}

## follow
Q: What has to be true before you can start a second server?
A: No server may keep something in its own memory that the others need, such as logins or uploaded files. That has to be in the database or in a shared storage.
Q: What if all of them come at the same moment?
A: Work that nobody has to wait for goes into a queue. And a limit per person protects the rest.

## mistakes
Beginning with Kubernetes.
Forgetting to say that you would measure first.

# twice
category: scenarios
level: 3
when: changing
prompt: Two people do the same thing in the same second, for example buying the last piece. What happens?
concepts: transactions, your-data

## asks
Beginners think of one person after the other. In reality, things happen at the same time. This question shows whether you have ever thought about it.

## explain
Look for places in your code that first check something and then save it. Between these two steps, a second request can come in. Both see "one left", and both take it. The check has to become one step with the change: a transaction, a condition in the update itself, or a rule in the database.

## answer
{race}
If the code first reads, then checks and then saves, both can pass the check. Then something is sold that isn't there.
I would put the check and the change into one step, for example with a transaction, or with a condition in the update: only if there is still one left.

## follow
Q: Can't you check it in the browser?
A: No. The two browsers don't know each other.
Q: What does the second person see?
A: A clear message: "Sorry, somebody was faster." So the server has to notice it and answer with an error, for example 409.

## mistakes
"That is very unlikely." With many people it happens every day.

# manipulate
category: scenarios
level: 2
when: server
prompt: Somebody changes the request in the browser before it is sent. What can they reach?
concepts: validation, permissions, front-back

## asks
Do you trust the browser? Everybody can open the developer tools and send any request they like.

## explain
Go through what your server takes from outside: numbers, prices, roles, the identity of the person. For each of them ask whether the visitor may decide it. What they may not decide, the server has to look up itself.

## answer
Everything that comes from the browser can be changed, so I don't trust it.
{guards}
{input}
A price or a role must never come from the request. The server looks them up itself.

## follow
Q: And if the request is encrypted with HTTPS?
A: That protects it on the way, against others. The visitor sits at the beginning of the way, and can change it before.
Q: How would you test your own project for this?
A: I would copy a request from the network view, change a number, and send it again.

## mistakes
"Normal users can't do that." One is enough.

# offline
category: scenarios
level: 2
prompt: Somebody uses your project on a train, and the connection breaks all the time. What do they experience?
concepts: waiting, failures

## asks
A project runs perfectly on the computer on which it was built. They want to know whether you think of real people.

## explain
Think it through: what is already on the screen stays. What needs the server fails or takes long. The important question is what the page says. And whether somebody who clicks "Save" three times gets three entries.

## answer
What is already loaded stays visible. Everything that needs the server fails, or waits.
{waiting}
The button should be switched off while a request is running, so that nobody sends it several times.

## follow
Q: How could it work without a connection?
A: The page keeps the changes on the device, and sends them later. Then I have to decide what happens if somebody else has changed the same thing in the meantime.
Q: How do you try this out?
A: The developer tools of the browser can simulate a slow connection, or none at all.

## mistakes
Never having tried it. It takes two minutes, and you will find something.

# limits
category: limits
level: 2
prompt: What are the limits of your project?
concepts: your-limits

## asks
They don't look for a reason to turn you down. They want to see whether you can look at your own work with some distance.

## explain
Name one or two real limits, not ten. For each: what it is, when it hurts, why it is all right today, and what you would do. With this order, a weakness becomes a proof that you understand your project.

## answer
{limit}
{tight_better}
For the current size that is all right. I would change it when it gets larger.

## follow
Q: Why didn't you do it right from the beginning?
A: "Because it would have made the first version more complicated, without helping anybody yet." Or honestly: "I didn't know it at that time. Today I would do it."
Q: Which limit would you remove first?
A: The one that hurts the people who use it most, not the one that is most interesting technically.

## mistakes
"It has none."
Apologising for everything.

# next
category: limits
level: 1
prompt: What would you add or improve next?
concepts: your-next

## asks
Can you tell important things from impressive ones? The reason counts more than the idea.

## explain
Name one thing, for whom it is, and why first. Then say what would have to change in the project: which data, which request, which page. So everybody notices that you know your way around.

## answer
{next}
{next_idea}

## follow
Q: How long would that take you?
A: Divide it into parts and estimate each one. "About two days: half a day for the data, one for the request and its tests, half a day for the page."
Q: Why isn't it there yet?
A: Because something else was more important. Say what.

## mistakes
"I would add AI", without saying what for.
Presenting it as if it already existed.

# again
category: advanced
level: 3
prompt: If you began again today, what would you do differently?
concepts: your-decisions, your-limits

## asks
This is a question for people with experience, and you have some now. It connects decisions, limits and what you learned.

## explain
Choose a decision that you can still explain, say why it was reasonable then, and what you know today. Don't throw everything away. "I would keep the structure, but …" sounds more grown-up than "I would do everything new".

## answer
I would keep the basic structure, because it is simple and works.
{tight}
{tests}

## follow
Q: Why not a completely new version?
A: Because the old one contains answers to many small problems that I have forgotten by now. Changing it step by step keeps them.
Q: Which decision would you make again in the same way?
A: Name one with its reason. It shows that you don't only see mistakes.

## mistakes
Changing everything. Then the question is why you didn't.

# trust
category: advanced
level: 3
prompt: How do you know that your project works?
concepts: tests, watching

## asks
"I tried it out" is an answer for today. They want to know how you find out tomorrow, after the next change.

## explain
There are three layers: small tests for single functions, tests for whole requests, and looking at the running project. You don't need all of them. But you should know which of your functions is the most dangerous one, and test this one first.

## answer
{tests}
I would first test what would cost somebody money or data if it were wrong.
After that, everything that has already broken once.

## follow
Q: What is the first test that you would write?
A: Choose a function with rules, for example one that calculates or refuses something, and name three cases: the normal one, the empty one and the forbidden one.
Q: Are 100 percent of tested lines a good aim?
A: No. It says that each line ran, not that the result was right. A few good tests for the important rules are worth more.

## mistakes
"I didn't have time for tests." Say what you would test first, then it is a plan.
Claiming tests that aren't there.
