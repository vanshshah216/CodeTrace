# project

## check
? You have thirty seconds. Which of these sentences would you leave out?
! level: 1
+ "The code is divided into 61 files." | Right. Nobody can do anything with this number. It says nothing about what the project does.
- "It is for people who share a flat." | Keep it. A person makes the project real.
- "Before, they always forgot who had paid." | Keep it. This is the problem, and without it nobody knows why the project exists.
- "Everybody sees at once who owes what." | Keep it. It is the most important thing that people can do.
? An interviewer asks: "Who uses it?" Nobody but you has used it so far. What do you say?
! level: 2
+ "So far only me and two friends who tried it. I built it for people who …" | It is honest, and still shows that you thought about a real person.
- "It has several thousand users." | One question about the server or the feedback is enough to notice that it isn't true.
- "Nobody. It was only for the course, and I never thought about who could use it." | It ends the conversation. Say for whom it would be useful.
- "Everybody can use it." | That is the answer of somebody who hasn't thought about it.
? The interviewer interrupts your introduction after ten seconds: "And how does the login work?" What is the best reaction?
! level: 3
+ I answer that question, and come back to the introduction only if they want it | They lead. An interruption is a good sign, because something interested them.
- I say that I will come to that later, and first finish the text that I have prepared for this | It looks learned by heart, and you ignore what they want to know.
- I start from the beginning again | They have already heard it.
- I say that the login isn't important | They asked, so it is important to them.
? A friend asks what a certain button in your project does. You say: "It calls the API." What is missing?
! level: 2
+ What the person gets from it | Right. "It saves the order, so that the shop can send it" is an answer for people. The API is only the way.
- The name of the file | A friend can't do anything with that, and neither can most interviewers at this point.
- The programming language in which it is written | It doesn't explain what happens.
- Nothing, it is complete | It is true, but nobody knows afterwards what the button is for.

# basics

## check
? You turn off the internet connection and click a button on a page that is already open. The menu opens. Why?
! level: 1
! needs: webapp
+ The code for the menu already runs in the browser | Right. Only what needs the server fails now.
- The server is on your computer | For most websites it isn't, and the menu would work anyway.
- The browser remembers what usually happens after such a click | A browser doesn't guess. It runs the code that it has loaded.
- The menu was saved in the database | A database keeps data, not the behaviour of a page.
? A colleague says: "Let's hide the button for deleting from normal visitors, then nobody can delete anything." What do you answer?
! level: 2
! needs: front-back
+ The request behind it can still be sent, so the server must check it | Right. Hiding is friendly, but it isn't protection.
- That is safe, because nobody can click on something that they don't even see | Everybody can see in the browser which requests exist, and send them.
- The database refuses it anyway | A database does what the server tells it, unless you set up rules there.
- Then the button should be deleted for everybody | Then those who may use it couldn't do so any more.
? A page shows the text "undefined" where a name should be. The server answers `{"fullName": "Mina"}`. What is the most likely reason?
! level: 2
! needs: json
+ The page asks for `name`, but the field is called `fullName` | Right. Both sides have to use exactly the same names.
- JSON can't transport names, because it was made for numbers and lists | It transports any text.
- The server is switched off | Then there would be no answer at all.
- The browser is too old | An old browser would have other problems. Here a field with this name is simply missing.
? You install a package, and it brings 300 other packages with it. Why does an interviewer find that worth a question?
! level: 3
! needs: packages
+ Each of them can contain mistakes or be attacked, and it all runs with the rights of your project | Right. That is why you check what you install, and keep it up to date.
- Because 300 packages are always too slow | Most of them don't influence the speed at all.
- Because it isn't allowed | It is allowed, and quite normal.
- Because professionals write everything themselves, and only beginners use the packages of other people | Then you would make mistakes that others solved long ago. It is a matter of weighing.
? You delete the folder `node_modules` by mistake. What have you lost?
! level: 2
! needs: packages
+ Nothing important, `npm install` brings it back | Right. The list of packages stands in `package.json`, and the exact versions in the lock file.
- Your own code | Your code is in other folders. If you wrote something in there, it was the wrong place.
- The database | It doesn't live in this folder.
- The list of all packages that your project needs | That is in `package.json`.
? Two shops use the same product list. One reads the database of the other directly, one asks its API. What is better about the API?
! level: 3
! needs: api, database
+ The owner can change their tables without breaking the other shop | Right. An API is a promise about what you get, not about how it is stored.
- An API is always faster, because it leaves the database out completely | It is even a bit slower, because it is one more station.
- Databases can only have one reader | They can have thousands.
- The API doesn't need a password | A good one does.

# technologies

## check
? "Would you use the same technologies again?" Which answer shows the most understanding?
! level: 3
+ "Yes, for this size. If … were different, I would look at … first." | Right. It names a condition under which the choice would be another one.
- "Yes, they are the best ones." | Best for what? The next question will be about exactly that.
- "No, everything was wrong, and today I would throw all of it away and begin again." | Then you should be able to say why, and it sounds as if you had learned nothing useful.
- "I don't know any others." | It may be true, but learn one alternative for each important choice. That is enough.
? A library that you use isn't developed any further. What is the real risk?
! level: 2
+ Security holes that are found from now on stay open | Right. It works today, but nobody repairs it tomorrow.
- It stops working on the day on which the support for it ends | Code doesn't expire. It runs like before.
- Your project becomes illegal | The licence stays the same.
- There is none | For a small tool without internet that may nearly be true, but not for a website.
? Somebody suggests a new framework that is "three times faster". What do you ask first?
! level: 3
+ Whether the framework is what makes our project slow | Right. Usually it is a query or the network. Then a faster framework saves nothing.
- Who has made it | It matters later, when you compare it seriously.
- How long it takes to change the whole project to the new framework | That is important, but only if there is a benefit at all.
- Whether it is popular | It helps when searching for answers, but it says nothing about your problem.
? You want to use a technology that you don't know, and there are two weeks left. What speaks against it most?
! level: 2
+ You will lose the time that you need for the project itself | Right. If learning is the aim, take more time. If the project is the aim, take what you know.
- New technologies are bad | Many are very good.
- Nobody may use something in a real project that they haven't learned before | Then nobody would ever learn anything.
- Interviewers dislike it | They like it, if you can explain why.

# architecture

## check
? Your page works, but no data appears. Where do you look first?
! level: 2
! needs: http
+ In the network view of the browser: was the request sent, and what was the answer? | Right. It tells you on which side of the arrow the problem is.
- In the database: does the table exist, and do the fields in it have the right names and types? | Maybe later. First find out whether the request ever got that far.
- In the CSS | It could hide something, but that is much rarer.
- I start the computer again | Then you don't know the reason, even if it helps.
? Why can the server be replaced by a new one without anybody losing their data?
! level: 2
! needs: database
+ The data is in the database, and the server only works with it | Right. That is one of the most important reasons for this division.
- The browsers keep a copy of everything | They only have what they show at the moment.
- The new server copies the whole memory of the old one before that is switched off | It begins with an empty memory.
- That isn't possible | It happens with every new version.
? An interviewer draws an arrow from the browser directly to the database and asks: "Why not like this?" What is the main reason?
! level: 3
! needs: front-back
+ Then the visitor would hold the key to the database and could make up any query | Right. Some services allow it, but only with strict rules in the database for every single row.
- A browser can only load pages, and isn't able to send anything to another computer by itself | It does nothing else all day.
- It would be slower | It would even be a bit faster, because one station is missing.
- Databases don't understand JavaScript | There are libraries for that.
? You draw your architecture, and the interviewer asks: "What travels on this arrow?" Which answer is the best one?
! level: 3
+ "A `POST` with the order as JSON, and the login in a header. Back comes the new number, or an error." | Right. You name the content, the proof of who it is, and both possible answers.
- "Data." | True for every arrow. Say which.
- "It's the connection between the two. Everything that one side needs from the other goes over it, all the time." | The question was what goes over it.
- "HTTP." | That is only the language, not the content.

# features

## check
? An interviewer points at a feature and asks: "What happens when I click here twice, very quickly?" What do you have to find out?
! level: 3
+ Whether two requests arrive, and whether the second one does harm | Right. Loading twice is harmless. Ordering twice isn't.
- Whether the button is large enough | It has nothing to do with it.
- Whether the computer is fast enough to tell the two clicks apart | Even a fast one lets you click twice.
- Nothing, nobody does that | Everybody does it, especially when the page is slow.
? Somebody opens `/orders/17` and changes the 17 in the address to 18. The order belongs to somebody else. What should happen?
! level: 3
! needs: permissions
+ The server notices that it isn't theirs and refuses | Right. The most common serious hole in student projects is that this check is missing.
- They see it, because they are logged in | Being logged in only says who somebody is, not what belongs to them.
- The browser prevents changing the address | Everybody can type any address.
- Nothing can happen, because nobody knows the numbers | 18 isn't hard to guess after 17.
? You explain a feature, and the interviewer looks puzzled. What helps most?
! level: 2
+ I give an example: "Say you are Mina and want to …" | Right. A person with a name and a goal makes every process easier.
- I use more technical words, so that my explanation gets more exact | If somebody is lost, more words don't help.
- I repeat the same sentence more slowly | They heard it. They didn't understand it.
- I go on to the next feature | Then two things are unclear.
? "Which feature are you proud of?" Which one do you choose?
! level: 2
+ One that I built myself and can explain down to the last function | Right. They will stay with it for ten minutes.
- The one with the most difficult name, because it sounds like a lot of work | Only if you can explain it to a child.
- The login, because everybody has one | It is fine if there was something special about it, otherwise it is rather ordinary.
- All of them equally | Then they choose, and perhaps the one that you know least.

# data

## check
? A shop saves the price of a product only at the product. What goes wrong with old orders when the price changes?
! level: 3
! needs: models
+ Old orders suddenly show the new price | Right. What was true at the moment of buying has to be copied into the order.
- Nothing, a price never changes | In a shop, it changes all the time.
- The old orders disappear from the list until somebody pays the rest | They stay, but they show something wrong.
- The database refuses the change | It doesn't know that this is a problem. You have to think of it.
? A list needs three seconds with 50,000 entries, although only 20 are shown. What do you check first?
! level: 3
! needs: indexes, pages
+ Whether all are loaded, and whether the field that is searched has an index | Right. These two are the reason in most cases, and both are quickly repaired.
- Whether the server needs more memory | It costs money, and the query stays as bad as before.
- Whether another database or another programming language would be faster for such lists | It would have to read all 50,000 as well.
- Whether the page uses too many colours | Colours don't cost seconds.
? "Delete my account." What do you have to think of, besides the person's own entry?
! level: 3
! needs: relations
+ What pointed to it, such as orders and comments, and whether some of it must be kept | Right. Invoices often have to be kept, comments can stay without a name.
- Nothing, one line is deleted | Then other entries point to nothing, and pages break.
- That the free number is given to the next person at once, so that there is no gap in the list | Exactly that shouldn't happen, or old links lead to a stranger.
- That the person can't sign up again | They usually may.
? Where should the rule stand that an e-mail address can exist only once?
! level: 3
! needs: models
+ In the database as a unique field, and in addition a friendly check before | Right. Only the database can prevent it when two people sign up in the same moment.
- Only in the form in the browser | Everybody can go around the form.
- Only in the server, which looks first whether the address exists, and then saves it | Between looking and saving, a second request can come in.
- In the README | A rule that nobody enforces isn't one.
? You are asked to draw your data. What do you draw first?
! level: 2
+ One box for each kind of thing, and lines for what belongs together | Right. The fields come afterwards, and only the important ones.
- All fields of all tables with their types, so that nothing is missing | You need ten minutes, and nobody sees the big picture.
- The database as a cylinder | It shows that there is one, but not what is in it.
- The queries | They only make sense when one knows the things.

# screen

## check
? A counter shows 5. You click, the variable changes to 6, but the screen still shows 5. What is the most likely reason in React?
! level: 2
! needs: state
+ The variable was changed directly, and not through its set function | Right. React only draws again if you tell it that something has changed.
- The browser is too slow, and shows the new number after a while | It draws sixty times in a second.
- The server didn't answer | A counter like this doesn't need a server.
- The number 6 isn't allowed | Any number is.
? A list is loaded from the server. Which three situations must the screen be able to show, besides the list itself?
! level: 2
! needs: waiting
+ Still loading, nothing there, and something went wrong | Right. Beginners often forget the last two, and then the page is simply empty.
- Red, yellow and green | Colours can help, but they aren't the situations.
- Small, medium and large | That is about the size of the screen.
- Before the login, during the login, and after the login | It can matter, but it isn't about loading a list.
? A form is checked in the browser, and the message appears at once. Somebody says: "Then we can save ourselves the check on the server." What do you say?
! level: 3
! needs: forms
+ No. In the browser it is a service, on the server it is protection | Right. A request can also be sent without your form.
- Yes, twice is unnecessary work | It is a bit of work, but without it anybody can store nonsense or worse.
- Yes, if the form is well made | Nobody has to use your form.
- No, because a browser isn't able to check what somebody has typed in | They can, and it is good that they do it.
? Two components far apart need the logged-in person. What is the simplest solution that still works well?
! level: 3
! needs: shared-state
+ Keep it in one place above both, or in a shared store, and let both read it | Right. One truth, two readers.
- Each component asks the server itself, again and again | It works, but it is slow, and for a moment the two may show different things.
- Copy it into both components, and remember to change both copies whenever the person changes | Sooner or later somebody forgets one of them.
- Write it into the address | Then everybody who sees the link sees it as well.

# server

## check
? A request should change something, but the author used `GET`. What can go wrong?
! level: 3
! needs: http, rest
+ Programs open such links on their own, for example search engines or a preview, and change something | Right. That is why GET must only read.
- Servers refuse every GET request that tries to change something, so the button would never work | They work, and that is exactly the danger.
- The answer can't be JSON | It can.
- Nothing, the names don't matter | Browsers, caches and search engines rely on their meaning.
? Your server answers every error with status 200 and the text "error". Who has a problem with that?
! level: 2
! needs: http
+ Every program that asks, because it thinks that it worked | Right. Programs look at the number, not at the text.
- Nobody, because the text says clearly what has happened | People can read it. Programs would have to search every text for the word.
- Only the database | It is already finished at this point.
- Only old browsers | It is the same in all.
? The check for the login stands in the list *after* the route for deleting. What happens?
! level: 3
! needs: middleware
+ Deleting runs without the check | Right. The order in which things are registered decides. This mistake is hard to see, because everything seems to work.
- The check runs anyway, before everything else | It has no special place. It is one station in the row.
- The server doesn't start | It starts without any complaint.
- Deleting runs twice | It runs once, but for everybody.
? A setting with the password of the database is missing on the new server. When would you like to notice it?
! level: 3
! needs: settings
+ When it starts, with a clear message | Right. A server that doesn't start is noticed at once. One that fails at the first order is noticed by a customer.
- At the first request that needs the database | Then a visitor finds it for you.
- Never, a default password is used | Then your real server might run with a password that stands in the code.
- After a week, in the log | A week is long.
? A person sends you a price together with the order: `{"product": 7, "price": 1}`. What does a good server do?
! level: 3
! needs: validation
+ It ignores the price, and looks it up itself | Right. Only take from outside what the outside may decide.
- It checks that the price is a number | 1 is a number. The person still pays too little.
- It believes it, because the page calculated it | The page runs on the computer of the visitor.
- It answers with 500 | 500 would mean that the server is broken.

# code

## check
? Two calls to other services take one second each, and don't need each other. How long do you wait at least?
! level: 3
! needs: async
+ One second, if both start at the same time | Right. Start both, then wait for both. With `await` one after the other, it would be two.
- Two seconds, because each one takes a second | Only if the second one begins after the first one has finished.
- Half a second | Neither of them gets faster.
- It depends on the size of the screen | It has nothing to do with it.
? You see a function with 200 lines. What is the best first step?
! level: 2
+ I look for parts that do one thing each, and give each of them a name | Right. The names alone make it easier to read.
- I delete the comments | It gets shorter, but not easier.
- I split it after every 50 lines, so that all pieces have the same length | Then you have four pieces that nobody understands alone.
- I leave it, because it works | It is often right not to touch it now. But you should know how you would do it.
? `user.address.city` stops the program with "Cannot read properties of undefined". What does the message tell you?
! level: 2
! needs: missing
+ `user.address` isn't there, so nothing can be read from it | Right. The thing before the last dot is missing.
- `city` is empty | Then you would simply get an empty value, without an error.
- `user` is spelled wrongly somewhere above this line of the code | Then the message would be about reading `address`.
- The server is switched off | Then the message would be a different one.
? Why is `catch (error) {}` with nothing in it a bad idea?
! level: 2
! needs: errors
+ The error disappears, and nobody ever learns that something went wrong | Right. At least write it to the log.
- It isn't allowed | It is allowed, and that's why it is found so often.
- It makes the program slow | It costs nothing.
- The program stops there at once, and all visitors see an empty page then | It goes on, with wrong or missing data.
? "Is your code clean?" What is a good way to answer?
! level: 3
+ I show one place that I like, and one that I would write differently today | Right. It shows that you have a measure, and can see your own work with some distance.
- "Yes, completely." | One long function is enough to prove the opposite.
- "No, it's chaos." | Then the interviewer will look for it.
- "It works, that's what counts. Nobody looks at the code of a finished project anyway." | It counts a lot. But others have to change it later.

# safety

## check
? The database of a shop is stolen. The passwords are stored as slow hashes with a salt. How bad is it for the customers?
! level: 3
! needs: passwords
+ Names and addresses are out, but good passwords are still protected for a long time | Right. Simple ones such as "123456" are guessed anyway, so everybody should change theirs.
- Not bad at all, because the whole database is unreadable without the salt and the hashes | Only the passwords are. All the rest is readable.
- All passwords are known at once | That would be so if they stood there in plain text.
- The shop can calculate the passwords back | Nobody can, and that is the idea.
? You deleted a key from the code, committed it, and pushed. Is the key safe now?
! level: 3
! needs: settings
+ No, it is still in the history, so it has to be replaced | Right. Make a new one and switch the old one off. Everything else is only cosmetic.
- Yes, because it isn't in the newest version any more, and only that one counts | Everybody can look at the older versions.
- Yes, if the repository is private | Everybody with access still sees it, and private ones become public sometimes.
- Only if nobody has looked at it yet | You can't know that. Programs search public code within minutes.
? What is the difference between "Who are you?" and "Are you allowed to do that?"
! level: 2
! needs: permissions
+ The first is the login, the second is the permission, and a server has to ask both | Right. English has two long words for it: authentication and authorization.
- There is none | Then everybody who has an account could do everything.
- The first is asked by the browser, the second by the server, so one of them is always enough | The browser may ask as well, but only the answer of the server counts.
- The second is only needed for administrators | It is also needed to keep two ordinary people apart.
? A search text is put directly into a SQL query. Somebody searches for `' OR 1=1 --`. What is the right repair?
! level: 3
! needs: injections
+ Hand the text over separately, as a parameter | Right. Then the database treats it as a text, whatever it contains.
- Remove all quotation marks and dashes from the text | There are many other ways, and now nobody can search for O'Neill.
- Hide the search field | The request can still be sent.
- Show an error for long texts | This one is short.
? "Is your project secure?" What is the best answer?
! level: 3
+ "These are the things I protected against, and this is what I haven't checked yet." | Right. Nobody can promise more than that, and it shows that you know the subject.
- "Yes." | Nobody can say that about any project. It invites the interviewer to look for the hole.
- "I don't know, I'm not an expert." | Name at least the login, the permissions and the input.
- "It's too small to be attacked. Nobody knows the address, and there is nothing to steal." | Attacks are made by programs, and they don't look at the size.

# trouble

## check
? Your project works on your computer, but not on the server. What do you compare first?
! level: 2
+ The settings, the versions, and the message in the log of the server | Right. The code is the same, so the difference is around it.
- The brand of the two computers | It is nearly never the reason.
- The number of visitors on both, because a server always has more to do | It can matter, but not if nothing works at all.
- Nothing, I upload everything again | If it helps, you don't know why. And it comes back.
? A request takes too long. The server waits for another service that doesn't answer. What is missing?
! level: 3
! needs: failures
+ A time limit, and a plan for what happens then | Right. Otherwise one slow service pulls everything down that waits for it.
- A faster server with more memory, so that it can wait better | It would only wait faster.
- A second browser | It waits as well.
- More patience | Visitors don't have it.
? You repair a bug. A week later it is back. What would have prevented this?
! level: 2
! needs: tests
+ A test that does exactly what went wrong | Right. It fails as soon as somebody brings the mistake back.
- A longer comment | It helps those who read it. The computer doesn't.
- Forbidding others to change the file | That can't be kept up for long.
- Nothing, bugs come back | Many do, but only where nobody checks for them.
? "Tell me about a mistake that you made." What does the interviewer want to hear most?
! level: 3
+ What I changed afterwards, so that it doesn't happen again | Right. Everybody makes mistakes. Learning from them is what makes the difference.
- That it wasn't really my fault, because the task wasn't clear enough | It says that you wouldn't change anything.
- That I never make mistakes | Nobody will believe it.
- How large the damage was | It is part of the story, but not its point.

# future

## check
? Suddenly a thousand times more people come. Which part of a typical web project gives up first?
! level: 3
! needs: scaling
+ The database, because everything comes together there | Right. Servers can be copied easily. The data has to stay in one common truth.
- The browser | Every visitor brings their own.
- The programming language, because each one has a fixed limit | It is rarely the limit.
- The address of the website | An address can't get tired.
? Your page is slow. A friend says: "Put a cache in front of it." What do you do first?
! level: 3
! needs: cache
+ Measure where the time is lost | Right. Maybe an index is missing. Then a cache only hides it, and brings new problems.
- Install the cache, it always helps | It helps when the same thing is read often. And you now have to decide when it is out of date.
- Buy a larger server | It may help for a while, but you don't know why it is slow.
- Remove pictures | A good idea if they are the reason. So measure.
? "What if ten million people used it?" You have never built something like that. How do you answer?
! level: 3
! needs: numbers
+ I calculate roughly how many requests per second that would be, and go from there to the first limit | Right. They want to see how you think. The numbers may be rough.
- I say that I have no experience with it | It is true. But then think aloud anyway.
- I name every technology that large companies use, such as Kubernetes, Kafka and microservices, so that they see what I know | The next question will be why you need them.
- I say that it will never happen | They know that. It is a game, and you should play along.
? Which sentence is honest about something you haven't built?
! level: 2
+ "I would put this into a queue, so that nobody has to wait for it." | Right. "I would" makes clear that it is a plan.
- "I use a queue for that. It is already part of the project, so nobody has to wait." | If it isn't there, that is simply wrong.
- "It scales without limits." | Nothing does.
- "The queue is nearly finished." | The next question is what is still missing.
