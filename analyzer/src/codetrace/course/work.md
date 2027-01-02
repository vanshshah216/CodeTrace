# tests
needs: reading, errors

## start
How do you know that your code works? You click through it once. Then you change something, and have to click through it again. After the tenth time, you don't do it any more, and that's exactly when something breaks.

A **test** is a small program that checks another one. It calls a function with known values and compares the result with what is expected: "`total([10, 20])` has to be 30." If it isn't, the test turns red.

There are three sizes. A **unit test** checks one function, takes milliseconds, and you have many of them. An **integration test** checks whether parts work together, for example a route with a real database. An **end-to-end test** operates the finished page like a person: open, type, click.

## why
Tests give you courage. With them, you can tidy up old code, and know within a minute whether everything still works. Without them, nobody dares to touch anything any more, and the code gets worse each month.

They also find the mistake where it was made. A red test says "the function `total` is wrong with an empty list". A visitor only says "it doesn't work".

## example
The climber checks each part: the rope (unit), the knot between the rope and the belt (integration), and then hangs on it with their full weight a metre above the ground (end-to-end). A perfect rope doesn't help if the knot is bad. And only testing the whole thing doesn't tell you what was wrong when you fall.

## inside
A good test has three parts: prepare, do, compare. In English, people say *arrange, act, assert*. It tests what comes out, not how it was done inside. Otherwise it breaks with each improvement, although nothing is wrong.

What do you test first? Not everything. First, what would be bad: money, permissions, data that gets lost. Then the borders: an empty list, zero, one, very many, a missing value. Bugs like to live there.

**Coverage** says which percentage of the lines ran during the tests. 100% doesn't mean that there are no mistakes: a line that ran without anybody comparing the result was not tested.

If a bug turns up, first write a test that shows it. It is red. Then repair the bug, and it turns green. So this bug can never come back unnoticed. That is called a **regression** test.

## fails
Tests that are sometimes red and sometimes green are worse than none: after a while, nobody believes them any more. The reasons are mostly the time, the order, or real servers on the internet. And a test that has never been red may not test anything at all. So break the code on purpose once, and see whether it notices.

## simpler
A test is a question with a known answer that the computer asks your code again and again.

## another
A spelling checker reads your text after each change, without getting tired. It doesn't find every mistake, and it doesn't tell you whether the story is good. But "teh" will never slip through again.

## remember
Unit: one function. Integration: parts together. End-to-end: the whole thing, like a person.
Many small tests, few large ones.
First test what would be bad, and the borders.
For every bug, first a red test, then the repair.

## cards
Q: You can only write three tests. For what?
A: For what would cost somebody money or data, for what broke before, and for what you are afraid to change.
Q: What is the difference between a unit test and an integration test?
A: A unit test checks one function by itself. An integration test checks whether several parts work together.
Q: What does an end-to-end test do?
A: It operates the finished application like a person, from the click to the database.
Q: Does 100% coverage mean that there are no bugs?
A: No. It only says that every line ran, not that the results were compared or that every case was tried.
Q: What is a regression test?
A: A test for a bug that was repaired, so that it can't come back unnoticed.

## check
? You find a bug in the calculation of the discount. What do you do first?
+ Write a test that shows the bug | It is red now, and later proves that the repair works.
- Repair it at once and forget it | Then it can come back, and nobody notices.
- Delete the discount | The visitors would notice that.
? Which case is most often forgotten for `average(numbers)`?
+ The empty list | It means dividing by zero.
- A list with two numbers | Everybody tries the normal case.
- The number 7 | It isn't different from other numbers.

# release
needs: tests, settings

## start
Your code works on your laptop. Now it has to get onto a server, so that others can use it. In the past, somebody copied files by hand. That was slow, and every time something was forgotten.

**CI** (continuous integration) means: with every change that is pushed, a computer runs the tests by itself. **CD** (continuous delivery or deployment) means: if everything is green, the new version is brought to the server, also by itself. The steps for this stand in a file in the project, for example in `.github/workflows`.

A **container**, usually with Docker, packs your program together with everything it needs: the language in the right version, the packages, the settings of the system. This box runs the same on every computer.

## why
"It works on my computer" is the most famous sentence in the trade. The reason is nearly always that the two computers are different. A container removes the difference. And because the steps are done by a machine, nobody forgets any at 11 at night.

Whoever releases often releases small changes. If something breaks, there are only ten new lines to look at, not a thousand.

## example
The pilot with 1,000 flights could take off without the list. He uses it all the same, because accidents don't happen when you know nothing, but when you believe that you have already done it.

The container is like the one on a ship. The crane doesn't care whether there are bananas or bicycles in it. Every port in the world can handle it, because the box is always the same on the outside.

## inside
A **Dockerfile** is the recipe for the box, line by line: take a small Linux with Node 22, copy the list of packages, install them, copy the code, start with this command. The finished result is called an image. A running image is a container.

The order of the lines matters for speed. What rarely changes comes first. If the packages are installed before the code is copied, Docker can reuse this step as long as the list stays the same.

There are usually several **environments**: development on your laptop, a test environment that looks like the real one (staging), and production, where the real users are. The code is the same everywhere, and only the environment variables are different.

And you need a way back. **Rollback** means: put the previous version back. This only works quickly if the old image is still there, and if the database can deal with both versions.

## fails
The build is red: read the *first* error, because the others often follow from it. It runs locally, but not on the server: an environment variable is probably missing. The new version doesn't work: first go back, then look for the reason, and not the other way round, because in the meantime real people are waiting.

## simpler
A machine checks every change and brings it to the server, always in the same way.

## another
A letter in a big company: write, have it checked, sign, envelope, post. If everybody did it their own way, half of the letters would have no stamp. With a fixed way, you only have to think about the text.

## remember
CI runs the tests with every change. CD brings the green version to the server.
A container packs the program with everything it needs.
An image is the packed box, a container is the running one.
Small releases, and always a way back.

## cards
Q: What is the difference between CI and CD?
A: CI checks each change by itself, for example with tests. CD then brings the checked version to the server.
Q: Which problem does a container solve?
A: The program runs the same everywhere, because it brings everything it needs along.
Q: What is the difference between an image and a container?
A: The image is the packed box. The container is a running copy of it.
Q: What is a rollback?
A: Going back to the previous version when the new one doesn't work.

## check
? The new version crashes for all visitors. What do you do first?
+ Go back to the old version | Then people can work again, and you can look for the reason in peace.
- Search for the bug until you have found it | Meanwhile, nothing works for anybody.
- Restart all laptops | The mistake is in the new version.
? The project runs on your laptop, but not on the server: "DATABASE_URL is undefined". What is missing?
+ The environment variable on the server | Your `.env` isn't uploaded, and that is right. The value has to be set there.
- A test | It could have shown it earlier, but it doesn't repair it.
- A second database next to the first one | It isn't about the number, but about the address.
