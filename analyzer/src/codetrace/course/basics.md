# program
title: What a program is, and what code is
gist: A program is a list of instructions that a computer follows exactly. Code is how people write that list.
minutes: 9

## start
A computer can't think. It can only do small things very fast: remember a value, compare two values, add numbers, show something on a screen, or send something to another computer. A program tells it which of these small things to do, and in which order.

Code is the text of a program. People write it in a programming language, such as JavaScript or Python. These languages look a bit like English mixed with mathematics, because they were made for people. The computer itself works with electrical signals, so another program first translates the text into something the machine can run.

The folder that you uploaded is exactly this: files full of instructions. Nothing in there is magic. Each line does one small thing, and many small things together make an application.

## why
Without programs, a computer would be a box that does nothing. You could build a separate machine for each task, like a calculator that can only calculate. Programs are the better idea: the machine stays the same, and only the instructions change. That's why the same laptop can play music, show a map and run your project.

There are many languages because tasks differ. Browsers understand JavaScript, so it is used for websites. Python is popular for data and machine learning, because very much is ready-made there. The ideas behind all of them are nearly the same, so what you learn here helps you with every language.

## example
Think of a recipe for pancakes. It says: take two eggs, mix them with flour, heat the pan, wait two minutes, turn the pancake. A cook who follows it needs no idea of their own.

Now imagine a cook who does literally everything the recipe says and nothing else. If you forget to write "turn off the stove", it stays on. If you write "add salt" twice, there is twice as much salt. That is how a computer reads code. When a program does something strange, it nearly always did exactly what was written. It just wasn't what the author meant.

The ingredients are the data, the steps are the instructions, and the finished pancake is the result.

## steps
Somebody writes instructions in a text file, in a language such as JavaScript.
A second program, called a compiler or an interpreter, reads the text and translates it.
The computer runs the instructions from top to bottom, one after the other.
Some instructions jump: they repeat a part, skip a part, or start a part that stands somewhere else.
The program ends, or it waits for something new to happen, such as a click or a request.

## flow
You write code | It is translated | The computer runs it | You see a result

## words
code: The text of a program, also called source code.
programming language: The rules for writing that text, such as Python or JavaScript.
to run: To let the computer carry out the instructions. People also say "execute".
bug: A mistake in the code that makes the program do something nobody wanted.
interpreter: A program that reads code and runs it at once, line by line. Python and Node.js work like this.
compiler: A program that translates all the code first, before anything runs. Java and TypeScript work like this.

## code
// Two instructions. The first remembers a number, the second shows it.
const price = 20;
console.log(price); // shows 20

## inside
Under the surface, the processor only knows very simple steps, such as "take the number in this place, add the number in that place". It does billions of them in a second. One line of your code becomes tens or thousands of these steps.

While a program runs, its values are kept in the memory, which is fast but forgets everything when the program stops. Whatever must survive has to be written somewhere else, into a file or a database. Remember this difference, because interviewers love it.

## fails
If an instruction makes no sense to the computer, there are two cases. A typing mistake, such as a missing bracket, stops the program before it starts: a syntax error. An instruction that is written correctly but can't be carried out, such as opening a file that doesn't exist, stops it in the middle: a runtime error.

The third kind is the nastiest. The program runs without complaint and gives a wrong result. No computer finds that for you. This is what tests are for.

## simpler
A program is a to-do list for a machine. The machine does exactly what the list says, very fast, and it never asks "did you really mean that?".

## another
Think of directions to a friend's house: "Go straight, turn left at the bank, stop at the red door." Those directions are a program, and you are the computer. If one step is wrong, you end up somewhere else, although you did everything correctly.

## mistakes
Thinking that the computer understands what you meant. It only follows what you wrote.
Being afraid of long code. Every file is a collection of short parts, and you can read one at a time.

## remember
A program is a list of instructions, and code is its text.
The computer does exactly what is written, not what was meant.
Values in the memory are gone when the program stops. What must stay goes into a database or a file.

## cards
Q: What is a program?
A: A list of instructions that a computer follows exactly.
Q: What is the difference between a syntax error and a runtime error?
A: A syntax error is badly written code that never starts. A runtime error happens while the program is running.
Q: Why does a program forget its values when it stops?
A: They are in the memory, which only lasts while the program runs. A database or a file keeps them.

## check
? A program runs without any error message, but shows a wrong total. What happened?
+ The instructions were carried out correctly, but they were the wrong instructions | The computer did what was written. The author wrote something other than what they meant, for example a plus instead of a minus.
- The computer made a small calculation mistake, which happens when it has a lot to do at once | Computers practically never calculate wrongly. Look in the code first.
- There must be a syntax error | With a syntax error, the program wouldn't have started at all.
? Where should a shop keep its orders, so that they are still there after a restart?
+ In a database or a file | Both keep data when the program stops.
- In a variable that is created when the program starts | A variable is in the memory. After a restart, it is empty.
- In the source code | Code holds instructions. It isn't changed for each order.

# reading
title: How to read code without being scared
gist: Almost all code is made of five things: values with names, functions, decisions, repetition and objects.
needs: program
minutes: 12

## start
You don't have to understand each character to understand code. When you read a newspaper in a language that you are learning, you look for the words you know and guess the rest. Code is easier, because it uses the same few building blocks again and again.

A **variable** is a name for a value. `const price = 20` means: from now on, `price` stands for 20. Good names tell you what a value is, so read the names first.

A **function** is a small program with a name. You write its steps once, and use them as often as you like. When you see `takeStock(order)`, the function `takeStock` is started, and `order` is given to it to work with. What is given to a function is called an argument. What it gives back is its return value.

A **decision** begins with `if`. The part below it only runs when the condition is true. **Repetition** begins with words like `for` or `map`: the same steps for each thing in a list. And an **object** is a bundle of values that belong together, such as a user with a name and an e-mail address. A dot opens it: `user.name`.

## why
If every value were just a number somewhere in the memory, nobody could follow a program. Names make it readable. Functions prevent that the same twenty lines are copied to ten places, where you would have to correct a mistake ten times. Decisions and repetition are what makes a program more than a list: it can react, and it can handle one order or a million with the same lines.

## example
Look at a kitchen. The jars have labels: sugar, salt, flour. These are variables: a name outside, a value inside.

On the wall hangs the recipe for tomato sauce. The recipe for pizza says "make tomato sauce", and doesn't repeat how that is done. So "tomato sauce" is a function, and the pizza recipe calls it.

"If the dough is too dry, add water" is a decision. "For each guest, bake one pizza" is repetition. And the shopping bag with everything for the pizza in it is an object: you carry one thing, and it holds many.

## steps
Read the name of the file. It usually tells you the topic, such as `order` or `login`.
Look at the first lines. `import` or `require` shows what the file borrows from others.
Find the functions and read only their names. Now you know what the file can do.
Choose one function. Look at what goes in (the names in the round brackets) and what comes out (`return`).
Go through its steps. At each call of another function, trust the name first, and look inside later.

## flow
File name | Imports | Function names | One function | Its steps

## words
variable: A name for a value, such as `price`.
function: Steps with a name, which can be started from anywhere.
argument: A value that is given to a function in round brackets. In its definition, it is called a parameter.
return value: What a function gives back when it is finished.
condition: Something that is either true or false, such as `stock > 0`.
object: Values that belong together under one name, such as a user with a name and an e-mail address.
array: A list of values in a fixed order. Python calls it a list.

## code
function total(items) {          // a function. It gets a list
  let sum = 0;                   // a variable that begins at 0
  for (const item of items) {    // repetition: once for each item
    if (item.price > 0) {        // a decision
      sum = sum + item.price;    // the dot opens the object
    }
  }
  return sum;                    // what comes back
}

## inside
When a function is called, the computer puts a bookmark at the current line, jumps to the function, and gives it a small fresh space for its own variables. At `return`, it throws this space away and goes back to the bookmark. Functions that call functions make a pile of bookmarks, the call stack.

This explains the long lists that you see with an error. They are called stack traces, and they are nothing but this pile: which function was started from where. Read it from the top and stop at the first line that is in a file of your own. That is usually where to look.

## fails
Three problems come up all the time. Something is used that doesn't exist, often because of a typing mistake in a name. Something is empty, and the code opens it anyway: "Cannot read properties of undefined" means that the thing before the dot isn't there. Or a function gets its arguments in the wrong order and quietly works with the wrong values.

## simpler
Code is boxes and machines. A box (variable) has a label and holds one thing. A machine (function) takes something in, works on it, and gives something back. The rest is just "if" and "again".

## another
Look at a vending machine. You put in money and a number: these are the arguments. Inside, there is a decision: is the money enough, and is this product there? Then something falls out: the return value. You can use the machine without knowing what is inside, and that's exactly how programmers use functions that others wrote.

## mistakes
Trying to read a project from the first file to the last. Follow one action of the user instead, from the click to the database.
Stopping at each unknown word. Mark it, go on, and come back.

## remember
Read names first: of the file, then of the functions, then of the variables.
A function takes arguments in and gives a return value back.
The dot opens an object: `user.name` is the name inside `user`.
"Cannot read properties of undefined" means: the thing before the dot is empty.

## cards
Q: What is a function?
A: Steps with a name. It takes values in (arguments) and can give one back (the return value).
Q: What does the dot in `order.price` mean?
A: Open the object `order` and take the value called `price`.
Q: What is a stack trace?
A: The list of functions that were running when an error happened, with the place where each one was called.
Q: What does "Cannot read properties of undefined" tell you?
A: The code opens something with a dot, but that thing doesn't exist.

## check
? What does this do? `if (user.age < 18) { return "too young"; }`
+ It gives back "too young", but only for users under 18 | The part in curly brackets only runs when the condition is true.
- It always gives back "too young" | Then the `if` would have no effect. The condition decides.
- It sets the age of the user to 18 and then gives back "too young" | It only compares. A change would look like `user.age = 18`.
? You see `sendMail(user.email)`. What is `user.email` here?
+ The argument: what the function gets to work with | It stands in the round brackets of the call.
- The return value: what the function gives back at the end | That is what comes back out of the function, not what goes in.
- The name of the function | That is `sendMail`.

# webapp
title: What happens when you open a website
gist: Your browser asks another computer for a page, gets an answer, and draws it. This conversation is the basis of every web project.
needs: program
minutes: 11

## start
When you type an address into a browser and press Enter, two computers talk to each other. One is yours. On it runs the browser, for example Chrome, and it is called the **client**, because it wants something. The other one stands somewhere else, often in a big hall with thousands of others. It waits all day for questions and answers them. It is called the **server**, because it serves.

The browser sends a **request**: "please give me the page with this address." The server prepares something and sends a **response**. This can be text, a picture, data, or an error message. The browser then draws on the screen what it received.

A page is rarely done with one request. First comes the page itself, and then the browser notices that it also needs pictures, colours and programs, and asks again for each of them. All of it together often takes less than a second.

## why
Why not simply install everything on each computer? Some things have to be the same for everybody. If a shop has one last pair of shoes, every visitor must see that it is the last pair. So there has to be one place that knows the truth, and everybody asks there.

Updates are the second reason. With an installed program, a million people would have to update. On the web, you change it once on the server, and everybody has the new version at the next visit.

## example
You sit in a restaurant. You can't walk into the kitchen and take what you want. You tell the waiter what you would like, the waiter brings the order to the kitchen, the kitchen cooks, and the waiter brings the plate back.

You are the client. Your order is the request. The kitchen is the server, and the plate is the response. The menu is important too: it lists what you may order. If you order something that isn't on it, you get a polite "we don't have that". On the web, that is the famous error 404.

You don't see how the kitchen works, and you don't need to. The kitchen can even get new cooks and a new stove without you noticing anything. This separation is exactly why the web works so well.

## steps
You enter an address or click a link.
The browser looks up which computer belongs to the name. This phone book of the internet is called DNS.
It opens a connection to that computer, mostly an encrypted one: that is the "s" in `https`.
It sends a request with the address of the page.
The server decides what to do, perhaps asks its database, and sends a response with a number for the result, such as 200 for "fine".
The browser draws the page, and asks for everything that is still missing.

## flow
You click | Request | Server | Database | Response | You see it

## words
client: The program that asks, mostly the browser.
server: A computer, or the program on it, that waits for requests and answers them.
request: A message that asks for something.
response: The answer to a request, with a number that says how it went.
URL: The address of something on the web, such as `https://example.com/products`.
DNS: The phone book of the internet. It finds the computer that belongs to a name.
localhost: Your own computer. `localhost:3000` means: a server that runs here, at door number 3000.

## code
GET /products HTTP/1.1        <- the request: please give me the products
Host: shop.example

HTTP/1.1 200 OK               <- the response: here you are
Content-Type: application/json

[{ "name": "Shoes", "price": 59 }]

## inside
The message travels in small packages through many devices: your router, your provider, several big exchange points. Each one only knows the next step. If a package gets lost, it is sent again. You notice nothing of this except a tiny delay.

A server doesn't need to be a special machine. Any computer becomes a server when a program on it waits for requests. When you develop, your laptop is both: the browser asks, and a program on the same laptop answers. That is what `localhost` means.

## fails
If the server is off, the browser shows "can't be reached". If it is there but doesn't know the address, you get 404. If its program breaks while it works on your request, you get 500. The number tells you where to look: numbers from 400 mean that the question was wrong, numbers from 500 mean that the server had a problem.

It can also just be slow. The visitor doesn't know why nothing happens, so a good page shows that it is loading.

## simpler
The browser asks a question over the internet. A computer far away answers. The browser turns the answer into a picture. That is all.

## another
It is like writing a letter to a library: "Please send me a copy of page 12 of this book." The librarian looks for the book, copies the page and sends it back. You are the client, the librarian is the server, and what is in the two envelopes are the request and the response. If the book doesn't exist, you still get a letter: "404, not found".

## mistakes
Believing that the page "is" on your computer. You only see a copy that the server sent.
Mixing up client errors (400 to 499) and server errors (500 to 599).

## remember
The client asks, the server answers. Always in this order.
A request goes out, a response comes back, with a number for the result.
200 is fine, 404 means not found, 500 means that the server failed.
`localhost` is your own computer.

## cards
Q: What is the difference between a client and a server?
A: The client asks, for example a browser. The server waits for requests and answers them.
Q: What do the numbers 200, 404 and 500 mean?
A: 200: it worked. 404: not found. 500: the server had an error.
Q: What does `localhost` mean?
A: Your own computer, when a server program runs on it.
Q: What does DNS do?
A: It finds the computer that belongs to a name like example.com.

## check
? You get the number 500. Where do you begin to look?
+ In the program on the server | Numbers from 500 mean that the server failed while it worked on the request.
- At the address you typed | A wrong address would give 404.
- In your internet connection | Without a connection, you wouldn't get any number at all.
? Why does a shop keep the number of shoes on the server, and not in each browser?
+ Because everybody has to see the same, true number | One place knows the truth, and all clients ask there.
- Because browsers can only store texts and pictures, but no numbers | They can, but each one would have its own.
- Because it is faster | Asking takes longer than looking at your own copy. Being right is more important here.

# front-back
title: Frontend, backend and database: three jobs
gist: The frontend is what people see, the backend decides and calculates, and the database remembers.
needs: webapp
minutes: 10

## start
Most web projects are divided into three parts, and each part has one job.

The **frontend** is everything that runs in the browser: the buttons, texts, colours and forms. It shows things and notices what the visitor does. The **backend** is the program on the server. It receives requests, checks whether they are allowed, follows the rules of the project and sends answers. The **database** keeps the information, so that it is still there tomorrow.

When you hear somebody say "I am a full-stack developer", they mean that they work on all three. "Stack" is the word for all the layers of technology that lie on top of each other.

## why
You could put everything into one part, but there is a problem with trust. Whatever runs in the browser is in the hands of the visitor. They can read it and change it. If the price of a product were calculated there, somebody would pay one cent for a laptop. So everything important is checked on the server, where visitors can't reach it.

The second reason is order. A designer can change a colour without touching the rules for discounts, and the database can grow without anybody changing a button.

## example
Take a bank. In the hall, there is a friendly counter with forms and signs: that is the frontend. Behind the glass, employees check your identity and your balance and decide whether you get the money: that is the backend. And in the cellar is the vault, where everything lies: that is the database.

No customer walks into the vault. Everybody has to go through the counter, and the employee behind the glass checks each time. It would be a strange bank if the customer wrote down on a note how much money they own, and the employee simply believed it. A backend that trusts the frontend does exactly that.

## steps
The visitor does something in the frontend, for example clicks "Order".
The frontend collects what is needed and sends a request to the backend.
The backend checks: who is this, are they allowed to do it, is the data complete?
It follows the rules of the project, such as "only if the product is in stock".
It reads from the database or changes something there.
It sends an answer, and the frontend shows it.

## flow
Frontend | Backend | Database | Backend | Frontend

## words
frontend: The part that runs in the browser and that people see.
backend: The part that runs on the server and decides.
database: The part that keeps information permanently.
full stack: All parts together, from the screen to the database.
user interface: What a person can see and operate, short UI.
business logic: The rules of the project, such as "an order needs at least one product".

## code
// Frontend: asks
const answer = await fetch("/orders", { method: "POST", body: cart });

// Backend: checks and decides
if (!user) return refuse(401);          // who are you?
if (product.stock < 1) return refuse(409); // a rule of the shop

// Database: remembers
await orders.insert({ user, product });

## inside
Frontend and backend are often written by the same person, sometimes even in the same folder and in the same language. They are still two programs on two computers, and the only connection between them are requests. A variable in the frontend doesn't exist in the backend. This surprises many beginners: if the backend needs something, it has to be sent.

Some modern tools blur the picture. With Next.js, one file can hold parts for the server and parts for the browser. And with Supabase or Firebase, the browser can talk to the database directly, and rules inside the database do the checking. The three jobs still exist. Only the place where they are done changes.

## fails
If the frontend breaks, one visitor sees a white page, and everybody else can go on. If the backend stops, pages may still open, but nothing can be loaded or saved. If the database is gone, almost nothing works. So the further back a part is, the more care it needs.

A typical mistake of beginners is to check something only in the frontend. A form that refuses an empty name is friendly, but no protection. Everybody can send a request without your form.

## simpler
Frontend: the face. Backend: the brain. Database: the memory.

## another
Take a cinema. The screen with the films and the seat plan is the frontend. The person who checks whether seat 14 is still free, and that students really show their card, is the backend. The list of sold seats is the database. If there were two lists, two people would sit on the same seat.

## mistakes
Checking rules only in the browser. The server has to check everything again.
Putting secret keys into the frontend. Everybody can read them there.

## remember
Frontend shows, backend decides, database remembers.
Never trust what comes from the browser. Check it again on the server.
The parts are separate programs. They only know what they send each other.

## cards
Q: What are the jobs of frontend, backend and database?
A: The frontend shows, the backend checks and decides, the database remembers.
Q: Why must the backend check everything again?
A: Visitors can change whatever runs in their browser, and send requests without your page.
Q: What does "full stack" mean?
A: All layers of a project together, from the screen to the database.

## check
? A form in the browser refuses negative numbers. Does the server still have to check that?
+ Yes, because a request can be sent without the form | The form is a help for honest visitors. The protection is on the server.
- No, the form has already refused every negative number before that | Anybody can send a request with another tool, and your form is never asked.
- Only if there are many visitors | One dishonest visitor is enough.
? Which part should decide whether a user may delete an order?
+ The backend | Only there can visitors not change the rule.
- The frontend, by hiding the button | A hidden button is no protection. The request can be sent without it.
- The person who designed the page | A design can't refuse a request.

# api
title: What an API is
gist: An API is the list of things that one program may ask another one for, and how to ask.
needs: webapp, front-back
minutes: 13

## start
API stands for "application programming interface". That sounds difficult, so look at the last word: an interface is the place where two things meet. The buttons of a remote control are an interface between you and the television. You press "louder", and you don't need to know what happens inside.

An **API** is such a set of buttons, but for programs. It says: these are the things you can ask me for, this is how you have to ask, and this is what you will get back.

In a web project, the frontend needs information from the backend all the time: the list of products, the profile of a user, whether a password is right. The backend offers an address for each of these wishes. One such address is called an **endpoint**. All endpoints together are the API of the project.

A request to an endpoint also says what should be done. This is the **method**. `GET` means "give me something, and change nothing". `POST` means "here is something new, please save it". `PUT` and `PATCH` change something that already exists, and `DELETE` removes it.

## why
Why do programs need to talk at all? Because no program knows everything. The browser doesn't know which products exist. The backend knows. A weather app doesn't measure the temperature, it asks a weather service.

And why with fixed rules? Because otherwise each side would have to know the inside of the other. With an API, the backend can be rewritten completely, perhaps even in another language. As long as the buttons stay the same, the frontend doesn't notice. It also allows several faces for one brain: a website and a phone app can use the same API.

## example
Go back to the restaurant. The menu is the API. It says what you can order, by which name, and roughly what you will get. You don't get access to the fridge.

"The soup, please" is a GET request: you want something that is there. "I would like to reserve a table for Friday" is a POST: something new is written into the book. "Please change it to Saturday" is a PUT or PATCH. "Cancel it" is a DELETE.

If you ask for something that isn't on the menu, the waiter says no: 404. If you want to go into the kitchen, he asks who you are: 401. And if the stove has just exploded, he comes back with an apology: 500.

## steps
The frontend needs something and chooses the endpoint, for example `/orders`.
It chooses the method: `GET` to read, `POST` to create.
It adds what the server needs to know: data in the body, and often a proof of who is asking.
The server finds the function that belongs to this method and address. This function is called the handler.
The handler checks, works, and asks the database if necessary.
It sends back a number and data, mostly in a format called JSON.
The frontend looks at the number first. If it is fine, it shows the data. Otherwise it shows a message.

## flow
Method + address | Handler | Check | Work | Number + data

## words
API: The things that a program offers to other programs, and the rules for asking.
endpoint: One address of an API together with its method, such as `GET /products`.
method: What should happen: `GET` reads, `POST` creates, `PUT` and `PATCH` change, `DELETE` removes.
handler: The function on the server that answers one endpoint. In some projects it is called controller or view.
body: The data that travels inside a request or response.
status code: The number in the response, such as 200 or 404.
header: Extra information about a message, such as who is asking.

## code
// The browser asks for one product
const response = await fetch("/api/products/7");   // GET is the default
if (!response.ok) showMessage("Not found");         // look at the number first
const product = await response.json();              // then take the data

// The server answers
app.get("/api/products/:id", async (request, response) => {
  const product = await Product.findById(request.params.id);
  if (!product) return response.status(404).json({ message: "Not found" });
  response.json(product);
});

## inside
On the server, a list decides which function belongs to which address. When a request arrives, the framework goes through this list and compares the method and the address. Parts with a colon or in brackets, such as `:id`, fit anything, and their value is handed to the function. So `/products/7` and `/products/8` need only one function.

Before the handler, other functions can run, for example one that checks the login. They stand in line like the people at a security check, and each of them can stop the request.

The server remembers nothing about the request before. Each request has to bring everything that is needed to answer it, also the proof of who is asking. That's why the browser sends it along every time.

## fails
A request can fail in many ways: the network is gone, the address is wrong, the login has expired, the data is incomplete, or the server has a fault. The browser's `fetch` doesn't treat a 404 as an error, so code that doesn't look at the number goes on happily with an error message instead of a product.

There is also a nasty case: the server did its work, but the answer got lost. If the browser simply sends a `POST` again, there may be two orders. A `GET` can be repeated without any harm, because it changes nothing.

## simpler
An API is a counter with a list of services. You say which service you want and hand over your papers. You get a result, or a reason why not.

## another
Think of a parcel locker. There are exactly two things you can do: hand in a parcel, or pick one up with a code. You don't know how the parcels are sorted inside, and you can't open other doors. The two functions of the display are the API, your code proves who you are, and the open door is the response.

## mistakes
Changing something with a `GET`. Browsers and search engines may call it without asking.
Not looking at the status code before using the data.
Saying "the API is the backend". The API is what the backend offers, not how it works inside.

## remember
An API is what a program offers to other programs, with fixed rules.
Endpoint = method + address, for example `GET /products`.
GET reads, POST creates, PUT and PATCH change, DELETE removes.
Look at the status code first, then at the data.
A GET can be repeated safely. A POST may do something twice.

## cards
Q: What is an API, in one sentence?
A: The set of requests that a program accepts from other programs, with the rules for asking and answering.
Q: What is an endpoint?
A: One address of an API together with its method, such as `POST /orders`.
Q: What is the difference between GET and POST?
A: GET reads and changes nothing. POST sends new data to be saved or processed.
Q: What is a handler?
A: The function on the server that answers one endpoint.
Q: Why is it dangerous to send a POST twice?
A: It may create the same thing twice, for example two orders.

## check
? You want to show a list of products. Which request fits?
+ `GET /products` | GET reads something and changes nothing.
- `POST /products` | POST would create a new product.
- `DELETE /products` | This would remove products.
? The server answers with 401. What does it want to say?
+ It doesn't know who you are | 401 means: please log in first, or prove again who you are.
- The address doesn't exist | That would be 404.
- Everything is fine | That would be a number from 200 to 299.
? The connection breaks after a `POST /orders`. Why can't the browser just send it again?
+ The first one may have worked, and then there are two orders | Only the answer was lost. The server can prevent it by recognising a repeated order.
- A POST can only be sent once a day | There is no such rule.
- The server has forgotten the address, and would answer with 404 | The address still exists, so it would accept the order again.

# json
title: JSON: how data travels
gist: JSON is a simple way to write data as text, so that every program can read it.
needs: api
minutes: 7

## start
Two programs want to exchange something, for example a product with its name and price. But one is written in JavaScript and the other one in Python, and in the memory, both keep it differently. They need a common way to write it down.

**JSON** is this way. It is plain text with a few rules. Curly brackets hold an object: names with their values. Square brackets hold a list. Texts stand in double quotes, numbers don't. That is nearly everything.

`{ "name": "Shoes", "price": 59, "sizes": [40, 41] }` says: here is one thing. Its name is Shoes, its price is 59, and it has a list of two sizes.

## why
Before JSON, every pair of programs had its own way, or they used formats that were long and hard to read. JSON won because it is short, because people can read it without a tool, and because practically every language can read and write it with one line.

## example
Imagine you move to another flat and pack boxes. On each box, you write what is in it: "kitchen: 6 plates, 4 cups". Whoever carries the boxes doesn't need to know how your cupboard looked. In the new flat, somebody reads the labels and puts everything into a different cupboard.

Your cupboard is the memory of the first program. The labelled box is JSON. The new cupboard is the memory of the second program. Packing is called *serialising*, and unpacking is called *parsing*.

## steps
The server has an object in its memory, for example a product from the database.
It turns the object into JSON text.
The text travels in the body of the response.
The browser receives the text and turns it back into an object.
Now the code can open it with a dot: `product.price`.

## flow
Object | JSON text | Network | JSON text | Object

## words
JSON: Short for JavaScript Object Notation. A way to write data as text.
key: The name in front of a value, such as `"price"`.
to parse: To turn text into something the program can work with.
to serialise: To turn data into text, so that it can be sent or saved.

## code
const product = { name: "Shoes", price: 59 };
const text = JSON.stringify(product);  // '{"name":"Shoes","price":59}'
const again = JSON.parse(text);        // an object again
again.price;                           // 59

## inside
JSON knows only six kinds of values: texts, numbers, true and false, `null` for "nothing", objects and lists. A date isn't among them. It travels as text, such as `"2026-01-31"`, and the receiver has to turn it into a date again. Functions can't travel at all, because JSON holds data and no instructions.

Because it is only text, reading JSON from a stranger doesn't run anything. But the content can still be nonsense: a text where you expect a number, or a missing key. That's why a server checks what it received before it uses it.

## fails
One comma too many makes the whole text invalid, and parsing throws an error. A frequent message is "Unexpected token < in JSON". It means that the browser expected JSON and got a web page, because web pages begin with `<`. Usually the address was wrong, or the server sent an error page.

## simpler
JSON is a list of labels and values, written so clearly that every program understands it.

## another
Think of the form at a doctor's: "Name: ..., born: ..., allergies: ..., ...". Everybody fills in the same fields, and everybody at the practice can read it, no matter in which language they think. JSON is such a filled-in form.

## mistakes
Forgetting that dates arrive as text.
Using data without checking that the expected keys are there.

## remember
JSON is text for exchanging data: `{ }` for objects, `[ ]` for lists.
Keys and texts stand in double quotes.
Turning text into an object is called parsing.
"Unexpected token <" means: you got a web page instead of JSON.

## cards
Q: What is JSON for?
A: To write data as text, so that programs in different languages can exchange it.
Q: What does "to parse" mean?
A: To turn text, such as JSON, into an object that the program can work with.
Q: What does the error "Unexpected token <" usually mean?
A: The code expected JSON but received an HTML page, often because of a wrong address.

## check
? Which of these is correct JSON?
+ `{ "name": "Ada", "age": 20 }` | Keys and texts in double quotes, numbers without.
- `{ name: "Ada", age: 20 }` | JavaScript allows this in code, but in JSON the keys need double quotes.
- `name = Ada, age = 20` | There are no brackets, colons or quotes, so no program knows what belongs to what.
? How does a date travel in JSON?
+ As text, and the receiver turns it into a date | JSON has no kind of value for dates.
- As a date, because JSON has its own kind of value for dates | JSON only knows texts, numbers, true and false, null, objects and lists.
- Not at all | It can travel, just written as text or as a number.

# packages
title: Packages, libraries and frameworks
gist: Nobody writes everything alone. Packages are code that others wrote and that your project uses.
needs: program, reading
minutes: 8

## start
Many problems were solved long ago: sending an e-mail, hiding a password, drawing a chart. It would be a waste to solve them again. So people publish their solutions, and everybody can install them. Such a published piece of code is called a **package**.

A **library** is a package that you call when you need it. You are the boss, and the library is a tool in your hand. A **framework** is bigger: it gives your whole project its shape, and calls *your* code at the right moment. You write the function that answers `/orders`, and the framework decides when it runs.

The packages of a project stand in a list: `package.json` for JavaScript, `requirements.txt` or `pyproject.toml` for Python, `pom.xml` for Java. One command reads the list and downloads everything.

## why
With packages you build in a week what would otherwise take a year. Often they are also better than what you would write yourself: thousands of people have used them and reported mistakes. For things like passwords and encryption, this is important. A home-made solution is practically always unsafe.

But each package is code from strangers in your project. It can have mistakes, it can be abandoned, and it makes the project bigger. So "why do you need this package?" is a fair question in an interview.

## example
You want to build a shelf. You don't make your own screws. You buy them, because a factory makes them better and cheaper. A box of screws is a library: you take one out whenever you need it.

A framework is more like a kit from a furniture shop. The holes are already drilled, and there is a plan. You add your part where the plan says so. You are faster, and the result will stand. In return, you can't easily build something the kit wasn't made for.

## steps
You find a package that solves your problem and check whether it is still looked after.
You install it with a command. The package manager writes it into the list of your project.
It downloads the package and everything that this package needs itself.
In your code, an `import` line makes it available.
You call its functions, or, with a framework, it calls yours.

## flow
List of packages | Install | Import | Use

## words
package: Code that somebody published and that you can install.
library: A package whose functions you call when you need them.
framework: A package that gives the project its structure and calls your code.
dependency: A package that your project needs.
package manager: The program that installs packages, such as `npm` or `pip`.
version: The number of a release, such as 4.18.2. A change of the first number can break your code.

## code
// package.json: what the project needs
"dependencies": {
  "express": "^4.18.2"
}

// in a file of yours
import express from "express";
const app = express();

## inside
Packages need packages themselves. A small project can easily have several hundred, and you chose perhaps ten of them. They end up in a folder such as `node_modules`. It isn't uploaded to GitHub, because everybody can download it again from the list.

A second file, for example `package-lock.json`, records the exact version of each package. Without it, your project could work today and be broken tomorrow, because one package released a new version overnight.

## fails
"Module not found" means that a package is in the code but wasn't installed. "It works on my computer" often means that two computers have different versions. And a package with a known security hole makes your project unsafe, although you didn't change a line. Commands such as `npm audit` look for that.

## simpler
A package is a finished part that somebody else made. You plug it in instead of building it yourself.

## another
When you cook, you may buy the pasta and make only the sauce. The pasta is a library. If you order a cooking box with all ingredients in portions and a recipe, that is a framework: quick and reliable, but you cook what the box intends.

## mistakes
Installing a big package for something that takes three lines.
Listing a package on your resume and not being able to say what it does in your project.

## remember
You call a library. A framework calls you.
The list of packages belongs in the project, the downloaded folder doesn't.
Be able to say for each important package: what it does here, and what you would use instead.

## cards
Q: What is the difference between a library and a framework?
A: You call a library when you need it. A framework gives the structure and calls your code.
Q: What is a dependency?
A: A package that your project needs in order to work.
Q: Why isn't `node_modules` uploaded to GitHub?
A: It is huge, and everybody can download it again from the list in `package.json`.

## check
? Who decides in a framework when your function for `/orders` runs?
+ The framework | You register the function, and the framework calls it when a request arrives.
- You, by calling it yourself | That is how a library works.
- The database | It only answers questions of your code.
? Why does a project keep a file like `package-lock.json`?
+ So that everybody gets exactly the same versions | Otherwise a new release of a package could break the project on another computer.
- To protect the packages with a password, so that nobody changes them | "Lock" means that the versions are fixed, not that something is secret.
- It is left over and can be deleted | Then the versions can change without anybody noticing.

# database
title: What a database is, and why nearly every project needs one
gist: A database keeps information permanently, finds it quickly, and lets many people use it at the same time.
needs: front-back
minutes: 11

## start
Your program has a memory, but it is a forgetful one. When the server restarts, everything in it is gone. A shop that forgets its orders each night isn't a shop. So information needs a place outside of the program: a **database**.

A database is a program of its own. It runs all the time, keeps the data on a disk, and answers questions such as "give me all orders of this customer". Such a question is called a **query**.

There are two big families. In a **relational** database, such as PostgreSQL or MySQL, the data stands in tables with rows and columns, like in a spreadsheet, and tables point to each other. In a **document** database, such as MongoDB, each entry is a document, similar to JSON, and can hold lists and other things inside. Both can do the job. They have different strengths.

## why
You might ask: why not simply write into a file? For a small list, that works. But then two people save at the same moment, and one overwrites the other. Or the power goes out while the file is half written. Or there are a million entries, and you have to read all of them to find one.

A database has solved these problems. It lets many people read and write at once, it makes sure that a change happens completely or not at all, and it finds one entry in a million in a few thousandths of a second.

## example
Think of the library of a university. The books don't lie in a heap. Each one has a number and a fixed place, and there is a catalogue. If you want all books by one author, you don't walk along the shelves, you look into the catalogue.

You also don't go into the storage yourself. You ask at the desk, and the staff there make sure that two people don't take the same book. The shelves are the tables, a book is a row, the catalogue is an index, your question is the query, and the desk is the database program.

## steps
The backend opens a connection to the database, usually with a name and a password.
It sends a query: read this, add that, change this, delete that.
The database checks whether the query is allowed and makes sense.
It looks for the fastest way to the data.
It sends back rows or documents, or confirms the change.
A change is written to the disk before the database says "done".

## flow
Backend | Query | Database | Disk | Result

## words
database: A program that keeps information permanently and finds it quickly.
query: A question or an order to the database.
table: Rows and columns about one kind of thing. MongoDB calls it a collection.
row: One entry of a table, such as one user. MongoDB calls it a document.
CRUD: Create, read, update, delete: the four things you do with data.
SQL: The language for asking relational databases.
primary key: A value that belongs to exactly one entry, mostly called `id`.

## code
-- a relational database, asked in SQL
SELECT name, price FROM products WHERE price < 50;

// the same question to MongoDB
db.products.find({ price: { $lt: 50 } }, { name: 1, price: 1 });

## inside
The database keeps often used data in its memory, and everything on the disk. Before it changes something, it writes the plan into a log. If the power goes out in the middle, it reads the log at the next start and finishes the change or removes it. This is how it can promise that no order is half saved.

Backends don't open a new connection for each query, because that takes time. They keep a few open and share them. That is called a connection pool.

## fails
If the database can't be reached, almost every request fails, because hardly anything works without data. If a query is slow, the whole page waits for it. And if somebody deletes the wrong thing, it is really gone, unless there is a backup. A backup only counts when somebody has tried to restore it.

## simpler
A database is a very tidy, very fast notebook that never forgets, and that many people can write in at the same time.

## another
Your phone's contacts are a small database. Each contact is an entry with the same fields: name, number, e-mail. You can add one, search one, change one and delete one. That is CRUD. And when you restart the phone, they are still there.

## mistakes
Mixing up the database (the program) and the data in it.
Saying "I used MongoDB because it is faster". Faster at what? Name a reason that fits your data.

## remember
The memory of a program forgets, a database doesn't.
CRUD: create, read, update, delete.
Relational means tables that point to each other. Document databases keep JSON-like entries.
A database also protects: many users at once, and a change happens completely or not at all.

## cards
Q: Why does a project need a database instead of just variables?
A: Variables are gone after a restart. A database keeps data permanently and lets many users work with it at once.
Q: What does CRUD stand for?
A: Create, read, update, delete.
Q: What is a query?
A: A question or an order that a program sends to the database.
Q: What is the difference between a relational and a document database?
A: Relational: tables with fixed columns that point to each other. Document: flexible, JSON-like entries.
Q: What is a primary key?
A: A value that identifies exactly one entry, mostly the `id`.

## check
? Why is a plain file not enough for the orders of a shop?
+ Two people may save at once, and searching gets slow | A database handles many users and finds entries quickly.
- Files can't hold text | They can. The problem is many users, speed and safety.
- Files are deleted as soon as the shop is started again | Files stay, just like a database.
? What does the R in CRUD stand for?
+ Read | You ask for data without changing it.
- Remove | That is the D, for delete.
- Restart | CRUD is about data, not about the server.
