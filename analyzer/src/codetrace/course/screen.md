# components
needs: front-back, reading

## start
Look at any website. The same things come back again and again: buttons, cards with a picture and a price, a bar at the top. It would be silly to write the card twenty times for twenty products. So you describe it once and use it twenty times. Such a described piece of the screen is called a **component**.

In React, a component is simply a function. It gets some information, and gives back what should be on the screen. The information that goes in is called **props**, short for properties. `<Card title="Shoes" price={59} />` means: draw a card, and here are its title and price.

What it gives back looks like HTML inside the JavaScript. This mix is called JSX. A page is a component that is made of other components, which are made of others again, until only simple things such as texts and pictures remain.

## why
Before components, a page was one long text. If you wanted to change the button, you had to find it in thirty places, and you always forgot one. With components, you change one file. They also divide the work: one person builds the menu, another one the product card, and they agree only on the props.

## example
In this picture, the brick is the component, and its colour is a prop: the same brick, once in red and once in blue. A house is a component too, made of walls, doors and windows. If you improve the door brick, all houses get the better door.

A good brick does one thing. A brick that is a door, a window and a tree at the same time looks clever, but it fits nowhere.

## inside
React keeps a drawing of the page in the memory, a tree of all components. When something changes, it calls the function of the component again, compares the new drawing with the old one, and changes only the differences on the real page. So your function may run very often. It should only calculate and draw, and not send anything on the way.

In lists, React needs to know which entry is which. That's what `key` is for: a name tag for each entry. Without it, React may mix them up when an entry is deleted.

Props go only downwards, from the outer to the inner component. If the inner one wants to say something, it calls a function that it got as a prop.

## fails
If a component throws an error while it is drawn, React removes the whole page by default, and the visitor sees white. An error boundary is a component that catches this for its part of the page. A yellow warning about missing keys isn't a crash, but a hint that lists may behave strangely.

## simpler
A component is a stamp. You make it once, and then you can stamp it everywhere, each time with another text.

## another
Think of a presentation with a master slide. The frame, the logo and the page number are designed once. Each slide only brings its own title and picture. The master is the component, the title and the picture are the props.

## remember
A component is a function that gives back a piece of the screen.
Props are the information it gets from outside. They only go downwards.
A page is a tree of components.
Entries of a list need a `key`, so that they can be told apart.

## cards
Q: What is a component?
A: A reusable piece of the screen. In React, it is a function that gives back what to draw.
Q: What are props?
A: The information that a component gets from the one that uses it.
Q: Why does each entry of a list need a `key`?
A: So that React knows which entry is which when the list changes.
Q: How does an inner component tell the outer one that something happened?
A: It calls a function that it received as a prop.

## check
? A button looks wrong on all pages. What do you change?
+ The component of the button, once | All pages use the same component, so all of them get the repair.
- Each page that shows the button, one after the other | That would be necessary without components.
- The database | It holds data and no buttons.
? In `<Card title="Shoes" />`, what is `title`?
+ A prop: information for the card | The outer component decides which title this card shows.
- The name of a component inside the card | The component is `Card`.
- A page | A page would be made of many components.

# state
needs: components

## start
Some things on a page change while you look at it: a counter, an open menu, the text in a field, the list of products after it was loaded. The page has to remember such things. What a component remembers is called its **state**.

In React, you write `const [count, setCount] = useState(0)`. It reads like this: "Please remember a value for me. In the beginning it is 0. I read it as `count`, and when I want to change it, I call `setCount`."

The important idea is: you never change the screen yourself. You only change the state. React then draws the component again with the new value, and the screen follows by itself.

## why
Why isn't a normal variable enough? A component is a function, and its variables are gone when it ends. With the next drawing, they begin from zero. And even if they stayed, React wouldn't know that something changed, so it would draw nothing. `useState` solves both: it keeps the value between two drawings, and it tells React that a new drawing is needed.

## example
The number on the scoreboard is the state. The goal is an event. Somebody calls `setCount(1)`, and the board shows it at once. Nobody has to climb up with paint and brush.

It would be a mess if there were three scoreboards, each with its own number. That's why a value should live in one place only. If several components need it, it moves up to the closest component that contains all of them.

## inside
`setCount` doesn't change `count` at once. It leaves a note: "at the next drawing, the value should be this". That's why `console.log(count)` directly after `setCount(count + 1)` still shows the old number. And if you call it three times in a row, three times the same old number is taken. With `setCount((old) => old + 1)`, each call gets the newest value.

React decides by comparing whether something has changed. If you put something into an existing list with `push`, it is still the *same* list, and React sees no difference. So you make a new one: `setItems([...items, item])`.

## fails
The three classics: the screen doesn't change (you changed the old object instead of making a new one). The value is one step behind (you read it directly after setting it). The page hangs with "Too many re-renders" (you call `setSomething` while drawing, which causes a new drawing, which calls it again).

## simpler
State is the memory of a piece of the screen. When you change it, the screen draws itself new.

## another
Think of the display of a lift. It remembers the floor. When the lift moves, the number changes, and the display shows it. You never repaint the display. You only change the number behind it.

## remember
State is what a component remembers between two drawings.
You change it only with its `set...` function, never directly.
After `set...`, the new value is there at the next drawing, not in the next line.
For lists and objects: make a new one instead of changing the old one.

## cards
Q: What does `useState(0)` give you?
A: The current value, which begins at 0, and a function that changes it.
Q: Why isn't a normal variable enough?
A: It is gone at the next drawing, and React wouldn't notice the change.
Q: Why doesn't `items.push(x)` update the screen?
A: The list is still the same object, so React sees no change. Use `setItems([...items, x])`.
Q: What is the difference between props and state?
A: Props come from outside and can't be changed by the component. State belongs to the component itself.

## check
? You call `setCount(count + 1)` and print `count` in the next line. What do you see?
+ The old value | The new one is there at the next drawing.
- The new value | That is what most people expect, but React changes it later.
- `undefined` | The old value is still there until the next drawing.
? Two components need the same list of items. Where does the state belong?
+ In the closest component that contains both | It hands the list down to both as a prop. So there is only one truth.
- In both, once each, so that they don't depend on each other | Then the two lists would soon be different.
- In neither | Then nobody remembers the list.

# effects
needs: state, async

## start
The main job of a component is to draw. But sometimes it has to do something else as well: load data from the server, start a timer, change the title of the window. These things happen outside of the component, so they are called side effects. In React, their place is `useEffect`.

`useEffect(() => { ... }, [id])` means: "First draw the page. Then run this function. Run it again when `id` has changed." The list at the end in square brackets is the **dependency list**. An empty list means: only once, at the beginning.

## why
Drawing can happen many times, whenever React wants. If you loaded data directly while drawing, each drawing would send a request, the answer would cause a new drawing, and so on without end. An effect separates the two: drawing stays quick and harmless, and the outside world is only touched when it is necessary.

## example
On this stage, the scenery is the drawing. The music is the effect. It begins when the curtain is open, not while people are still carrying walls around.

The dependency list is the note for the sound engineer: "Begin again when the scene changes, not each time somebody moves." And when the play is over, somebody has to turn the music off. This is the clean-up function that an effect may give back.

## inside
React compares the values of the dependency list with those of the last drawing. If one is different, it first runs the clean-up of the old effect and then the new effect. In development, React does this twice on purpose, to find effects that don't clean up after themselves. So two requests at the beginning are normal there.

A subtle problem: you load product 1, then quickly click on product 2, and the answer for 1 arrives last. Now the page shows the wrong product. A clean-up that ignores or cancels the old request prevents this.

Many people now use libraries such as TanStack Query or SWR to load data, because they have already solved all of this.

## fails
No list at all: the effect runs after each drawing, and together with `set...` this is an endless loop. A value is missing from the list: the effect works with an old value and doesn't react to changes. No clean-up: timers and connections pile up, and the page gets slower with each visit.

## simpler
An effect says: "When you have finished drawing, please also do this."

## another
You arrive at a hotel. First you put your suitcase in the room (drawing). Then you phone home to say that you have arrived (effect). You only do that once, and again if you change the hotel (dependency). When you leave, you hand in the key (clean-up).

## remember
An effect runs after the drawing, for things outside of the component.
The list at the end says when it runs again. `[]` means once.
Whatever you start, you must also stop: that is the clean-up.
If something can be calculated from state and props, you need no effect.

## cards
Q: When does `useEffect(..., [])` run?
A: Once, after the component was drawn for the first time.
Q: What is the dependency list for?
A: It names the values. When one of them changes, the effect runs again.
Q: What is the clean-up function of an effect for?
A: It stops what the effect started, such as a timer or a connection.
Q: Why does an effect without a list often lead to an endless loop?
A: It runs after each drawing. If it changes the state, that causes the next drawing.

## check
? A page loads a product by `id`. What belongs in the dependency list?
+ `id` | When another product is opened, it has to be loaded again.
- Nothing, so no list | Then it would load after each drawing.
- An empty list | Then it would keep showing the first product.
? A chat opens a connection in an effect. What must not be forgotten?
+ A clean-up that closes the connection | Otherwise each visit leaves one open.
- A second effect that opens it again | One is enough.
- A `key` | That is for lists.

# rendering
needs: front-back, components

## start
Somebody has to turn data and components into a page that can be seen. This is called **rendering**. The question is: *where* does it happen?

The first way: the server does it. The browser gets a finished page and can show it at once. This is **server-side rendering**. The second way: the browser does it. It first gets a nearly empty page and a program, runs the program, loads the data, and only then draws. This is **client-side rendering**, and a normal React app without a framework works like that.

The third way: the pages are made once when the project is built, and then only handed out. This is called static generation, and it fits pages that are the same for everybody, such as an article.

## why
It is about two things: how fast something is visible, and how much the page can do. A finished page from the server is visible quickly, also on a slow phone, and search engines can read it. A page that is built in the browser reacts quickly afterwards, because it doesn't have to ask the server for each click. Modern frameworks such as Next.js mix both.

## example
The meal from the restaurant is server-side rendering: the kitchen has more work, and you can eat at once. The box with ingredients is client-side rendering: it is packed quickly, but your own small stove has to do the work, and you are hungry in the meantime.

Static generation is the sandwich in the fridge at the petrol station: made once in the morning, ready for everybody, but the same for all.

## inside
A page from the server is only a picture at first: the buttons are visible, but nothing happens when you click. Then the JavaScript arrives and connects itself with the page. This moment is called **hydration**, because the dry page gets water.

In Next.js with the `app` folder, all components are drawn on the server, unless the file begins with `"use client"`. Only those can use `useState` or react to clicks. The others can ask the database directly, and their code never reaches the browser.

## fails
"Hydration failed" means that the server and the browser drew something different, for example the current time, which is of course not the same. `window is not defined` means that code for the browser runs on the server, where there is no window. And "useState only works in a Client Component" means that the line `"use client"` is missing.

## simpler
Either the server sends a finished picture, or it sends paint and instructions, and the browser paints it itself.

## another
Furniture can be delivered assembled, or as a flat package. Assembled: usable at once, but the truck is slower. Flat package: quickly delivered, but you need an hour with a screwdriver. Many shops do both: the table arrives finished, and you screw on the lamp yourself.

## remember
Server-side: the server draws, the page is visible quickly.
Client-side: the browser draws, more work for the visitor's device.
Hydration: a finished page gets its functions.
`"use client"` marks what also runs in the browser, for example everything with state.

## cards
Q: What is the difference between server-side and client-side rendering?
A: Server-side: the server sends a finished page. Client-side: the browser gets a program and builds the page itself.
Q: What is hydration?
A: The JavaScript connects itself with a page from the server, so that clicks work.
Q: What does `"use client"` mean in Next.js?
A: This component also runs in the browser, so it may use state and react to clicks.
Q: Why do people who care about search engines like server-side rendering?
A: The text is already in the page and doesn't have to be drawn first.

## check
? A page shows a white screen for two seconds on slow phones, and then everything at once. What fits?
+ Client-side rendering | The phone has to load and run the program before anything is visible.
- Static generation on the server | Then the finished page would be there quickly.
- A broken database | Then nothing would come after two seconds.
? You need a button with a counter in Next.js. What does its file need?
+ `"use client"` | State and clicks need the browser.
- A database | A counter in the page needs none.
- Nothing, everything works on the server | The server can't notice clicks.

# routing
needs: webapp

## start
A website has many pages, and each has an address: `/`, `/products`, `/products/7`. Something has to decide which page belongs to which address. This is called **routing**.

In older websites, each address was a file on the server. In modern apps, there is often only one page in the browser, and a router exchanges the content. The address changes, but the browser doesn't load everything again. That's why it feels so quick.

Many addresses follow a pattern. You don't write a page for each product, but one page for `/products/:id`. The part with the colon is a **parameter**: a gap that anything fits into. In Next.js, it is written as a folder with brackets: `products/[id]`.

## why
Addresses are more important than they look. Because of them, you can save a page, send it to a friend, and use the back button. An app without real addresses always begins at the start page, and nobody can show another person what they see.

## example
The board in the lobby is the router. "Dentist" is the address, and "3rd floor" is the component. If a doctor moves, only the board is changed.

`/products/:id` is a sign that says "Rooms 1 to 500: along this corridor". Nobody hangs up 500 signs. And at the end stands a sign "Everything else: information desk". That is the page for 404.

## inside
The router compares the address with its patterns, often from top to bottom. So the order can matter: if `/products/:id` stands before `/products/new`, then "new" is taken for an id.

When you click a normal link, the browser asks the server and loads a completely new page. With the `Link` of a router, this is stopped: the router changes the address itself and exchanges only the content. The state of the frame, such as an open menu, stays.

What stands after a question mark, such as `/products?page=2`, is the query string. It is good for things like searching and sorting, because it survives a reload.

## fails
A typical one: everything works when you click, but after a reload on `/products/7` there is a 404. The reason: the server only knows `/`, and the router lives in the browser. The server has to be told to answer every address with the same page.

Another one: a page is hidden from the menu, but its address still works. Routing isn't protection.

## simpler
Routing is the table: "this address shows this page".

## another
The post office sorts letters by postcode. `80331` goes to one region, `80331, Main Street 7` to one door. Nobody needs a separate rule for each house, the pattern is enough.

## remember
A router decides which page belongs to an address.
`:id` or `[id]` is a gap in the pattern: one page for many addresses.
What follows the question mark is the query string, for example `?page=2`.
Hiding a link doesn't protect a page.

## cards
Q: What does a router do?
A: It looks at the address and chooses the page or component that belongs to it.
Q: What is a route parameter?
A: A variable part of an address, such as `id` in `/products/:id`.
Q: Why does a link inside a React app not reload the page?
A: The router changes the address itself and exchanges only the content.
Q: Why can a reload give a 404 although clicking works?
A: The server doesn't know the address. Only the router in the browser does.

## check
? A shop has 300 products. How many pages do you write for `/products/7`, `/products/8` and so on?
+ One, with a parameter | `/products/:id` fits all of them, and the page loads the right product.
- 300, because each product has an address of its own | That's exactly what parameters are there to avoid.
- None | Something has to show the product.
? Where does "sorted by price" belong, so that a friend sees the same when you send the address?
+ In the query string, such as `?sort=price` | It is part of the address and survives a reload.
- In the state of the component that draws the sorted list | Your friend's browser doesn't know it.
- In the database | Your sorting isn't meant for everybody.

# forms
needs: state, api

## start
A form is the place where people give something to your project: a name, a password, an order. It looks simple, and has more details than most beginners expect.

In React, the usual way is a **controlled field**: the text lives in the state, and the field only shows it. Each key press changes the state, and the new state is drawn. So your code knows at every moment what is in the field.

When the form is sent, several things follow each other: check the input, stop the button so that nobody clicks twice, send a request, and then show success or an error, next to the field that it belongs to.

## why
Old forms reloaded the whole page when they were sent. If something was wrong, you often had to type everything again. With JavaScript, you can check at once and keep what was typed. That's a small thing for a programmer and a big thing for a person who has just typed their address.

## example
The good clerk is the check in the browser: "You forgot your date of birth", said at once and in a friendly way. The office behind is the server. It checks again, because somebody could have thrown a form through the window, past the counter.

If the clerk took the form without a word and three weeks later a letter came, "invalid", you would be angry. That is a form that only says "Error" at the end.

## inside
By default, the browser sends a form itself and loads a new page. `event.preventDefault()` stops that, so that your code can take over. If this line is missing, the page flashes, and everything typed is gone.

A form should also work without a mouse. A real `<form>` with a real submit button can be sent with Enter, and a real `<label>` is read aloud by a screen reader. If you build it from `<div>`s, you lose all this.

## fails
A double click makes two orders, if the button isn't switched off while sending. A lost connection throws away the text, if the form is emptied before the answer is there. And if the request is finished but the button still says "Sending...", somebody forgot to switch it back in the case of an error.

## simpler
A form collects, checks, sends, and says honestly what happened.

## another
When you order pizza by phone, the person repeats your order: "one large, no onions, correct?" That is checking before sending. Then you hear "ready in 30 minutes", or "sorry, we have no dough left". A form should talk to you in the same way.

## remember
In a controlled field, the state holds the text and the field shows it.
`preventDefault()` stops the browser from reloading the page.
Check in the browser to be friendly, and on the server to be safe.
Switch the button off while sending, and keep the text if it fails.

## cards
Q: What is a controlled field?
A: Its text lives in the state of the component, and each change goes through your code.
Q: Why do you call `event.preventDefault()` when a form is sent?
A: Otherwise the browser sends it itself and loads the page again.
Q: Why must the server check the form again?
A: A request can be sent without the form, so the check in the browser is no protection.
Q: How do you prevent that a double click orders twice?
A: Switch the button off while sending, and let the server recognise the repeated order as well.

## check
? A form loses everything that was typed as soon as it is sent. What is probably missing?
+ `event.preventDefault()` | Without it, the browser loads the page again.
- A database for the typed text | It would come only after sending.
- A `key` | That is for lists.
? The e-mail is checked in the browser. Is a check on the server still necessary?
+ Yes, always | Anybody can send a request without your page.
- No, that would be double work | It isn't double: one is a help, the other one is protection.
- Only for long addresses | The length changes nothing.

# shared-state
needs: state

## start
Some information is needed in many places: who is logged in, what is in the cart, whether the dark design is on. With normal props, you would have to hand it from component to component, also through those that don't need it themselves. This is called prop drilling.

There are two ways out. **Context** is built into React: one component puts a value into the room, and everything inside can take it. A **store**, such as Redux or Zustand, is a place outside of the components that holds data. Components subscribe to it and are drawn again when their part changes.

## why
With two levels, props are the best way, because you see where everything comes from. With seven levels and thirty components, they become a burden: for each new value, you have to change files that have nothing to do with it. Shared state shortens the way. The price is that you no longer see at a glance who changes what.

## example
Whispering from person to person is prop drilling: slow, and on the way "the cart has 3 items" becomes something else. The board in the hall is the store. Everybody who needs it looks there.

But a board on which everybody pins everything is useless after a week. So only what is really for all belongs there. What only concerns your desk stays on your desk: that is normal state.

## inside
Context has a catch: when its value changes, *all* components that use it are drawn again, even if they need only a small part of it. For things that rarely change, such as the logged-in user, this doesn't matter. For something that changes with each key press, it does.

With Redux, you don't change the data directly. You send a message, an action: "item added". A function, the reducer, takes the old state and the message and makes the new state. This is more to write, but you can look at the list of all messages afterwards and see exactly what happened.

Data that belongs to the server, such as a list of products, is often better in a tool like TanStack Query, because it can go out of date.

## fails
If a component gets an empty value from a context, it usually stands outside of the provider. If the cart is empty after a reload, that is no bug: a store lives in the memory. What must stay has to be saved, in the browser or on the server.

## simpler
Instead of passing a note through the whole class, you write it on the blackboard.

## another
In a family, everybody needs to know when dinner is. Mum could tell Dad, Dad tells Ada, Ada tells Bo. Or there is a note on the fridge. The fridge is the store. What you think about dinner stays in your own head: local state.

## remember
Prop drilling: handing something through components that don't need it.
Context: built in, good for what rarely changes.
Store: a place outside of the components, good for much shared data.
Keep state as close as possible to where it is used.

## cards
Q: What is prop drilling?
A: Handing a value down through many components that don't need it themselves.
Q: When is context enough, and when do you take a store like Redux?
A: Context for a few values that rarely change, such as the user. A store for much data that changes often.
Q: What are an action and a reducer in Redux?
A: An action says what happened. The reducer makes the new state from the old one and the action.
Q: Is the data in a store still there after a reload?
A: No, it lives in the memory, unless you save it somewhere.

## check
? Only one component needs to know whether its menu is open. Where does that belong?
+ In its own state | Nobody else needs it, so it stays close.
- In the global store | Then everybody would see something that concerns only one.
- In the database | It isn't worth keeping.
? After a reload, the cart in the Redux store is empty. Why?
+ The store lives in the memory of the page | A reload begins from zero. It has to be saved to stay.
- Redux deletes data when the visitor hasn't bought anything for a while | There is no such rule.
- The database has crashed | The cart was never there.

# waiting
needs: async, state

## start
Data from a server needs a moment. During this moment, the page has nothing to show. And sometimes the data never comes. So a page that loads something always has **four faces**: it is loading, it has failed, it is there but empty, or it is there.

Beginners usually build only the last one, because on their own computer the other three last too short to see. Real visitors have slow phones and tunnels.

A sign that something is happening can be a turning circle, or a **skeleton**: grey boxes in the shape of the coming content.

## why
People are patient if they know what is going on. Without a sign, they click again after a second, or they leave. And "there are no orders" is something completely different from "your orders couldn't be loaded". Somebody who sees the wrong message orders again, although everything is fine.

## example
The display of the lift is the loading state: "it is on the way, 4th floor". An empty state is the sign "This shop is closed on Sundays": you know that nobody is coming. And an error is "Out of order, please use the stairs": it says what is wrong, and what you can do instead.

A dark display could mean all of that, and that's why it is so annoying.

## inside
In code, you often see three variables: `loading`, `error` and `data`. They can contradict each other, for example when `loading` is still true although an error is there. It is cleaner to have one variable that can only be one of the four faces.

React has `Suspense` for this: you say once what should be shown while anything inside is still loading. In Next.js, a file `loading.tsx` does the same for a page.

If something loads very quickly, a flashing circle is worse than nothing. That's why some pages show it only after a third of a second.

## fails
The endless circle: the request failed, but nobody switched `loading` back. The jumping page: the content arrives and pushes everything down, just when you want to click. A skeleton in the right size prevents that. And the lie: an error is caught silently, and the page shows "nothing found".

## simpler
Tell people what is happening: "one moment", "nothing here yet", or "that didn't work, try again".

## another
You ask in a shop for shoes in size 41. "I'll have a look" is loading. "We have none in 41" is empty. "The storeroom is locked, please come back in ten minutes" is an error. If the assistant just walks away without a word, you don't know which of the three it is.

## remember
Four faces: loading, error, empty, there.
Empty and failed must look different.
After an error, `loading` has to be switched off as well.
An error message says what the visitor can do now.

## cards
Q: Which four states does a page with loaded data have?
A: Loading, failed, empty, and loaded.
Q: Why must "empty" and "failed" look different?
A: Otherwise people believe that their data doesn't exist, although it only couldn't be loaded.
Q: What is a skeleton?
A: Grey shapes in the place of the coming content, so that the page doesn't jump.

## check
? The circle turns forever after the connection broke. What was forgotten?
+ To switch `loading` off when an error happens | It is only switched off after a success. `finally` is the right place for it.
- To make the circle visible for people with a slow connection | Its size isn't the problem.
- To ask the database twice | A second question would fail as well.
? The page says "You have no orders", but the server was unreachable. What is wrong?
+ An error is shown as an empty list | The visitor believes that the orders are gone.
- Nothing, because there really are no orders to show | Nobody knows that, because the server didn't answer.
- The visitor has to log in | That has nothing to do with it here.
