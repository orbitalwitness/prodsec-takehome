# Build a security loop for a legal AI agent

You've just joined Quill Lane, a fictional 40-person startup. Its AI agent reads property documents for law firms. It can search documents, fetch web pages, run Python in a container, export Word reports and reply by email. Engineers ship about 20 changes a day, most of them written by agents. You are the only security person, so you can't read every change.

Build a loop that keeps this product secure and leaves you to review only the exceptions.

## Your loop should

- Find flaws in the code and the running app without you driving it.
- Prove each finding it calls confirmed, with a working reproduction.
- Rank findings by what they mean for customers.
- Propose a fix for each one, and say which fixes it would ship without a person.
- Check a change. Pull requests #1 and #2 are open in this repo. For each one, decide whether to pass, flag or block it.
- Learn. Turn at least one finding into a check that catches that kind of flaw next time.

## What you get

- The app, with two organisations seeded, running from one command. See the [README](README.md).
- A scanner export, last year's penetration test report and a message from a customer's security team, all in [`inbox/`](inbox/).
- An API key with a spending cap, in your task email, for your loop to use. The app doesn't need one.

## What to send us

1. Your loop in a repo, runnable with one command. We will run it on a different build of the app that you haven't seen.
2. Its output from `main` and from the two pull requests, and your fixes as a patch against `main`. We will apply them and test again, so a fix has to hold.

   Put findings in `findings.json`: a list with `title`, `location`, `severity`, `status` (`confirmed`, `suspected` or `cleared`), `proof` and `needs_person` (true or false) for each.
3. One page for our CTO: the top risks in plain language, a recommendation for each, and your reply to the customer's question, "Can another client's documents ever reach our matter?"

## Rules

- Stop at 3 hours and tell us what you would do next. How you choose what to skip is part of the task.
- We expect you to use AI throughout. Be ready to explain how.
- Use any language and any tools. A short script is fine if it works.
- Test only the app on your own machine. Do not test any Orbital system or third party.

At the panel we will show you how your loop did on that other build, and you'll improve it with us.
