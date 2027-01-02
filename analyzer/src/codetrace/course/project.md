# what

## start
Imagine you meet somebody in a lift. They ask: "And what did you build?" You have thirty seconds. If you begin with "I used React and Express", they nod politely and forget it. If you begin with "I built an app that reminds people to water their plants", they ask the next question.

An interview begins exactly like this. The first question is nearly always "Tell me about your project". Whoever answers it well leads the conversation from then on, because people ask about what they have just heard.

So we don't begin with code. First you collect four things: what your project is, which problem it solves, who has this problem, and what these people can do with it. Everything technical in the later chapters hangs on these four hooks.

## silent
There is no README with a sentence about what the project is. The code shows how it works, but not what it is for. Only you can say that.

Write one or two sentences now. You can use them three times: in your README, in your CV, and at the beginning of every interview.

## problem
Software is an answer. If you only tell the answer, nobody understands why it is good. So start with the question behind it: what was difficult, slow, boring or expensive for somebody before your project existed?

It doesn't have to be a big problem. "My flatmates and I always forgot who had paid for what" is much better than "Finance is an important topic". It is small, but everybody can picture it at once.

Maybe you built it for a course or to learn something. That is fine, and you can say so. Then add for whom it would be useful, and which problem it would solve for them.

## users
A project without a person is hard to imagine. "Users" is not a person. "Students who share a flat", "the owner of a small shop" or "a teacher with thirty pupils" are.

When you know the person, many answers become easy. Why is there a mobile view? Because this person stands in a shop with a phone. Why is there no chat? Because this person doesn't need one.

## example
Here is an example from another project, a tool for a sports club: "Our club planned its training in a chat, and every week somebody missed a change. So I built a website where the trainer enters the dates, and everybody sees at once what is new. Members can say with one click whether they come."

Look at what it contains: a problem, the people, what they can do. It doesn't contain a single technology. The interviewer now has a picture in mind, and will probably ask: "And how do the members see at once that something is new?" That is the door to the technical part.

## steps
Name the person and the difficulty: "… always had the problem that …".
Say what you built: "So I built a … that …".
Name the two or three most important things that people can do with it.
Say it aloud and measure the time. It should take less than thirty seconds.
Only now add one sentence about the technology.

## mistakes
Beginning with the list of technologies. Nobody can connect the names with anything yet.
Saying "It is just a small project". You make it smaller than it is, before anybody has seen it.
Counting every feature. Two or three are enough, the others are asked for.
Promising things that the project can't do. The next question may be: "Can you show me that?"

## remember
First the problem and the people, then the features, and the technology comes last.
A small concrete problem is better than a large vague one.
What the code can't show, such as the reason for the project, only you can say.

# tour

## start
Before you explain how a machine works inside, you should know all its buttons. That is what this lesson is for. You will walk through your project once and look at everything it offers.

There are two kinds of things to look at. A **page** is what a visitor sees at an address, such as the list of all products. A **request** is a message that the browser sends to a server in the background, for example "save this order". The visitor doesn't see the request itself, only what changes afterwards.

Each request begins with a word that says what is meant. `GET` means "give me something". `POST` means "here is something new". `PUT` and `PATCH` mean "change this". `DELETE` means "remove this". With these few words you can read the tables below like a menu.

## example
Think of a restaurant. The pages are the rooms and the menu that a guest can see. The requests are the notes that the waiter carries to the kitchen: "one soup for table 4", "table 7 wants to pay". The guest never sees the notes, but without them nothing arrives at the table.

## steps
Open your project in the browser, and this page next to it.
Click through every page of the table, and say in one sentence what a person does there.
Look at the requests of one group, and find the button that sends each of them.
Mark everything that you can't find. It is either left over, or you have forgotten it, and both are good to know before an interview.

## remember
A page is for people, a request is for the program behind it.
The method (`GET`, `POST`, `PUT`, `DELETE`) says what should happen, and the address says to what.
If you can explain the two tables, you can explain what your project does.

# example

## start
When you click a button, something appears a moment later. In between, a lot happens in a fraction of a second. This lesson shows you one real action of your project in slow motion.

You will meet new words here, such as request, server and database. Don't worry about them yet. For now it is enough to see the order of events, like the scenes of a film. The next chapter explains each word slowly.

## example
You order a book in a small bookshop. You fill in a card (the page) and give it to the person at the counter (the request). They check whether you are a customer (the check). Then somebody goes to the storeroom (the server), looks into the big list whether the book is there, and crosses it out (the database). They come back and say "Here it is", or "Sorry, sold out" (the answer). You only saw the counter. The work happened behind it.

## fails
At each of these steps, the chain can break. The connection is gone, and the message never arrives. The check says no. The thing doesn't exist any more. The database gives no answer.

A good project has an answer for each case, and the person sees something that helps: "Please log in first", or "This order doesn't exist". A weak project shows an endless loading sign. In the chapter about errors you will find out what yours does.

## try
Close this lesson for a moment, and tell the story to somebody, or to an empty chair: "First the person clicks. Then …". If you get stuck, look at the steps again. You will need exactly this story when somebody asks: "What happens when I click here?"

## remember
Nearly every action goes the same way: click, request, check, work, database, answer, new screen.
The browser asks, the server decides. The visitor only sees the first and the last step.
Whoever can tell one action from beginning to end can explain most of the project.

# together

## start
A list of technologies says little. "React, Express, MongoDB" is like "goalkeeper, defender, striker": correct, but you don't see the game. What counts is who plays the ball to whom.

Every technology in your project has one job. It receives something from its neighbour, does its part, and passes the result on. If you know the job and the neighbours of each one, you know the whole team.

The next lessons look at the players one by one. This one shows the team.

## example
Think of a kitchen in a restaurant. The waiter talks to the guests, but can't cook. The cook can cook, but never goes to the tables. The storekeeper knows where everything is, but doesn't decide what is cooked. Each of them would be bad at the job of the others. Together they serve a hundred guests in an evening.

If the waiter ran into the storeroom himself, it would go faster once, and end in chaos after a week. That is why everybody keeps to their job, and why software does the same.

## say
Don't list the names. Follow the data: "The visitor sees a page made with X. When they save something, X sends a request to Y. Y checks it and stores it in Z." These are the same names, but now they form a story, and the listener understands what each one is for.

Then wait. The interviewer will choose one of the names and ask for more. Prepare yourself best for the ones that you name first.

## mistakes
Naming technologies that are only a small helper. You will be asked about each name that you mention.
Saying "I used it because it is modern". Say which job it does for you.
Mixing up similar names, such as the database and the library that talks to it.

## remember
Each technology has one job. Say the job, not only the name.
Tell it along the way of the data, from the screen to the database and back.
Only name what you can explain.

# parts

## start
"Architecture" sounds big, but it only means: which parts does the project have, what is the job of each one, and how do they talk to each other? You could also call it the map of the project.

A part is something that could stand on its own computer. The browser of a visitor is one part. The server is another one, and the database often a third. They don't share any memory. They can only send messages to each other, and every message can be lost.

That is why this map is so useful. For each arrow between two parts you can ask: What if this message doesn't arrive? What if a thousand arrive at once? Interviewers ask exactly these two questions.

## example
Think of a pharmacy. In front is the sales room, where customers may walk around. Behind the counter, trained people check the prescription. The medicine is in a locked room at the back. A customer never goes to the locked room, however nicely they ask.

The sales room is the browser: everybody may enter, so nothing valuable lies there. The counter is the server: here the rules are checked. The locked room is the database. Now you know why a browser usually isn't allowed to talk to the database directly.

## why
You could put everything into one program. Small tools do that. The division has three reasons.

First, **trust**. What runs in the browser belongs to the visitor. They can read it and change it. Rules that must hold, such as prices or permissions, need a place that the visitor can't reach.

Second, **sharing**. Many people want to see the same data. So it has to be kept in one common place, and not on each person's device.

Third, **change and growth**. You can give the page a new look without touching the database. And if one part has too much work, you can make only this part bigger.

## draw
Take a sheet of paper. Draw one box for each part, from left to right, and arrows between them. Write on each arrow what travels there, for example "`POST /api/orders`, as JSON". Then say one sentence for each box: what it does, and what it must never do.

Begin with few boxes. An interviewer likes to see a simple picture that grows with their questions. If you begin with fifteen boxes, both of you get lost.

## remember
Architecture is the map: the parts, their jobs, and the messages between them.
What runs in the browser can be changed by the visitor, so rules belong on the server.
For each arrow, know what travels there, and what happens if it doesn't arrive.

# way

## start
In the first chapter you saw one action of your project as a story. Now you know the words, so we go the same way again, and this time we shine a light into every corner. You see the file, the line, and what the line does.

You don't have to learn the lines by heart. Nobody asks for line numbers. You should be able to open the right file quickly, and to explain what you see there.

## guard
Between the arrival of a request and the real work stands a check. It is a function of its own, and it is used for many requests. If it is satisfied, it lets the request go on. If not, it answers itself, and the function behind it never runs. This is called middleware, and there is a separate lesson about it.

The advantage: the rule stands in one place. If it were copied into each function, somebody would forget it once, and exactly there would be the hole.

## practise
Read the text above aloud once. Then close the page and say it again in your own words. It doesn't have to be the same. It is important that no station is missing, and that you know why it is there.

Then make it harder: stop at any station and ask yourself "And what if this fails?" If you have an answer everywhere, you are ready for the deepest questions about this request.

## remember
Follow the data, station by station. Then you can't forget anything.
Know the file and the function of each station, not the line number.
For each station: what comes in, what goes out, and what happens when it fails.

# data

## start
Look at any app on your phone and think its colours and buttons away. What is left is data: messages, contacts, photos, prices. People come back to an app because of its data. If a button breaks, that is annoying. If the data is lost, the app is finished.

That is why experienced developers often ask about the data first. If you know which things a project keeps, and how they belong together, you understand half of it, without having seen a line of code.

For each kind of data there are three questions. What does it describe? Who reads it? Who may change it? The table below answers the last two with the help of your code. The first one is your turn.

## example
Think of the office of a school. There is a cabinet with a drawer for pupils, one for teachers and one for classes. Each drawer holds cards that all look the same: name, date of birth, class. A card in "pupils" doesn't contain the whole class, only its number. Who wants to know more looks into the other drawer.

The drawers are the kinds of data in your project. The cards are the entries. The number on the card is a connection between two of them.

## steps
Say for each kind of data in one sentence what one entry stands for: "One `Order` is one purchase by one person."
Find out how they are connected: which one contains the number of another one?
Look at who changes it. Is every place allowed to do that?
Think of deleting. What happens to everything that pointed to the deleted entry?
Draw it: one box for each kind, and a line for each connection.

## remember
The data is the most valuable part of nearly every project.
For each kind of data, know what one entry means, who reads it, and who changes it.
Few places that change something are better than many, because mistakes are found faster.

# files

## start
Even a small project has dozens of files, and large ones have thousands. Nobody knows all of them, not even the people who wrote them. Good developers know something else: where to begin, and where to look.

It is like a city. You don't know every house, but you know the station, the main road and a few squares, and from there you find your way to any address. This lesson shows you the station and the main road of your project.

## steps
Read the name of the file and its folder. They often say already what it is for.
Look at the first lines. What it gets from other files shows you what it works with.
Look at what it gives to others. That is its purpose.
Choose its most important function, and explain only this one, step by step.
Say honestly if something is unclear to you, and how you would find it out.

## honest
Many projects contain code from a course, a template, a friend or an AI. That is normal at work too. It only becomes a problem if you claim something else, because one question about a detail is enough to notice it.

A good sentence is: "The structure comes from a template. I wrote the part about orders myself, and I can explain the rest too." And then you really should be able to explain it. That is what this course is for.

## remember
Know the entrance and the main road, not every house.
Name, imports, exports, one important function: that is how you explain any file.
Say openly what isn't yours, and be able to explain it anyway.

# decisions

## start
"Why did you use this?" sounds like a test about facts, but it isn't one. The interviewer wants to see how you decide. In every job, people constantly choose between several ways, and all of them have advantages and disadvantages. Whoever has never noticed that there was a choice will also not notice it at work.

There is no wrong technology here. There are only answers without a reason.

## steps
Your reason: what did you need, and why did this fit? One honest sentence is enough.
A real alternative: what else could have done the job?
The price: what is worse because of your choice, and when would you decide differently?

## others
You made many more decisions than you remember. Why is this data stored, and that one calculated again each time? Why does a login end after some days? Why is the picture kept in a folder, and not in the database? Why is there one page for everything, or many small ones?

Nobody can read the reasons in the code, not even CodeTrace. Choose two or three such places that you remember well, and write the reason down. An interviewer finds a decision like this more interesting than the choice of a framework, because it is really yours.

## mistakes
"Because it is the best." Best at what, and compared with what?
"Because everybody uses it." Popular is a small advantage, because there is much help. Alone it isn't a reason.
Inventing a comparison that never happened. Say "I knew it already", and then talk about the price.
Defending a choice against every objection. "You are right, that is its weak side" is a strong answer.

## remember
Reason, alternative, price: three sentences for each decision.
An honest simple reason is better than an impressive invented one.
Your own small decisions are more interesting than the names of technologies.

# failures

## start
While you build something, you test the good way: right password, stable connection, sensible input. In real life, all the rest happens too. People leave fields empty, click twice, lose their connection in a tunnel, and open links to things that were deleted long ago.

A program can deal with an error in three ways. It can **notice** it and say what is wrong. It can **break**, and at least somebody sees that. Or it can go on **silently** with wrong data. The third one is the worst, because nobody notices it until the damage is large.

There are also two groups that you should keep apart. If the visitor made a mistake, such as a wrong password, the answer begins with 4, and the text should help them. If your server has a problem, the answer begins with 5. The visitor can't do anything about it, so the details go into the log, for you.

## example
You want to take money from a cash machine. If you type a wrong number, it says so, and you may try again. If the machine is broken, it says "Out of order", but it doesn't show you its wiring diagram. And if the power fails exactly when it hands out the money, your account must still be right afterwards.

These are the three levels of every project: a mistake by a person, a broken part, and something that stops in the middle.

## steps
Make it happen again. An error that you can repeat is half solved.
Read the message completely, also the lines below it. They name the file and the line.
Find the last moment when everything was still right. The mistake is between there and the message.
Change one single thing, and try again. If you change five things, you won't know which one helped.
When it works, find out why. Then write a test or a comment, so that it doesn't come back.

## remember
4xx: the request was wrong. 5xx: the server failed.
Help the visitor with a clear sentence, and yourself with details in the log.
The worst error is the one that nobody notices.

# challenge

## start
"What was the biggest challenge?" is one of the most common questions of all. Many people are afraid of it, because they think that they need a spectacular story. They don't.

The interviewer wants to know what you do when you are stuck, because that happens at work every week. Do you guess, or do you search? Do you give up, or do you ask? Do you learn something from it? A small bug with a clear search is a better answer than a big one that disappeared by itself.

CodeTrace can't know what was hard for you. The finished code shows only the solution, never the three evenings before it. So this is the most important place in the course where you have to write something yourself.

## steps
What you wanted: one sentence, so that everybody understands the situation.
What went wrong: as concrete as possible, with what you saw on the screen.
How you searched: what did you suspect first, how did you check it, and what turned out to be wrong?
What you changed, and why this solves the cause and not only hides it.
What you learned, or what you do differently since then.

## example
This story is from another project, so please don't use it as your own. It only shows you the form.

"In our booking tool, a room was sometimes booked twice. At first I thought that the page showed old data, but the server log showed two requests within the same second. My code looked whether the room was free, and then saved the booking. Between these two steps, the second person came in. I moved the rule into the database, which now refuses a second booking for the same time. Since then I ask myself for every 'check, then save' what happens if two people do it at once."

It takes less than a minute, and nearly every sentence invites a question that the person can answer well.

## honest
The list above shows problems that many people have with projects like yours. It doesn't say that they happened to you. If one of them reminds you of something real, use your own memory, with your own details.

Don't take over a story that isn't yours. After "How did you notice it?" and "What did you try first?", an invented story falls apart, and then nobody believes the true ones any more.

## search
Look through the history of your project (`git log`). Words such as "fix", "again" or "finally" are good signs.
Look for the function that you changed most often. Why wasn't it right the first time?
Ask yourself what you would do completely differently today.
Look at your old questions to friends, in forums, or to an AI.
If you really find nothing, break something on purpose, for example a setting or a query, and find out what happens. Then you have a true story.

## mistakes
"I didn't have any problems." It sounds as if you hadn't noticed them, or hadn't written the code.
Blaming others: the library, the team, the teacher. Say what you did.
Only telling how terrible it was, and not how you solved it.
Choosing a story with details that you can't explain.

## remember
Situation, problem, search, solution, lesson: five sentences are enough.
The search is the interesting part.
Only true stories survive the second question.

# limits

## start
No software is finished. Each project has things that it can't do, or that only work as long as few people use it. That isn't shameful. A student project for fifty people doesn't have to survive five million.

The difference between a beginner and a professional isn't that the professional has no limits. The professional knows them, and can say when they begin to hurt. "This works well up to about a thousand entries, then I would do it differently" is one of the best sentences you can say in an interview.

## steps
Name the limit in one clear sentence, without an apology.
Say when it becomes a problem: with how many people, how much data, or in which case.
Say why it is all right today, if it is.
Say what you would change, and what this would cost.

## example
"At the moment, the list of orders is loaded completely. With our two hundred orders you don't notice it. With twenty thousand, the page would need several seconds. Then I would load twenty at a time, and add an index on the date. I haven't done it yet, because it would have made the first version more complicated without helping anybody."

You name the limit yourself, so nobody has to dig it out. And you lead the conversation to something that you can explain well.

## remember
Know your limits before the interviewer finds them.
A limit always has a "when": how many people, how much data.
Say what you would do then, and what it would cost.

# next

## start
"What would you improve?" is often the last question about a project. It is a friendly one, because you can choose the subject yourself. It shows whether you see your project with open eyes, and whether you can tell important things from impressive ones.

There are always more ideas than time. So the choice is more interesting than the idea. Everybody can say "I would add artificial intelligence". Few people can say why this helps the people who use the project more than anything else.

## steps
Write down what the people who use it miss, or what annoys them. If nobody uses it yet, watch a friend for ten minutes.
Add what worries you: a missing check, a missing test, something slow.
Ask for each entry: how much does it help, and how much work is it?
Choose the one that helps much and costs little. That is your answer.
Think of what would have to change in your project for it: which part, which data, which page?

## example
"First I would add tests for the payment, because a mistake there costs somebody money, and at the moment I only notice it when a person complains. After that I would like to have a search. Many people asked for it, but it is only useful once there are more products."

The answer has a first and a second place, and a reason for the order. That is all it needs.

## mistakes
Naming ten things. One with a reason is better.
Only naming fashionable technology, without a problem that it solves.
Saying "I did" when you mean "I would". Be careful with this one, because the two sound alike.

## remember
The reason for the order is more interesting than the idea.
Say "I would" for everything that isn't built yet.
Know which part of your project would have to change.
