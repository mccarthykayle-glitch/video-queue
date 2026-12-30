# Instructions for GitHub Copilot

This repository makes one YouTube Short a day for 15-Minute Fix, which teaches beginner IT support. Each video is one JSON script in `queue/`. When its date comes, a workflow turns the script into a video that is posted publicly, so facts must be right before a script is merged.

## Adding a script

- Add one new file, `queue/YYYY-MM-DD-short-topic.json`. One video a day, so never reuse a date from `queue/`, `early/` or `done/`.
- Do not change any other file unless the owner asks. `done/`, `feed.xml` and `state.json` are written by the workflows.
- Work on a branch and open a pull request. The owner reads the script and merges it.

## Writing rules

- Check facts against the vendor's own help pages and put the links in the pull request, not in the JSON. If you cannot open a page, say so there. Never invent a link.
- 80 to 110 spoken words. Hook first, then 2 or 3 useful steps, one takeaway, one question.
- Short plain sentences, British spelling, no hype. Never invent stories or results.
- Only safe steps. Say when a work computer needs the IT team.
- `say` is spoken. `show` is the short text on screen, up to about 40 characters a line. Leave `show` out if it is not needed.
- `kind` is `points`, or `terminal` for a command. In a terminal scene, a typed command starts with `> `.
- For letters or numbers that a voice reads wrongly, write `{shown|spoken}`, like `{DNS|D N S}`.
- YouTube title under 60 characters. No `<` or `>` in the title or description.

## Shape of the file

```json
{"format":"short","footer":"15-Minute Fix",
 "youtube":{"title":"...","description":"Two sentences.\n\nPractise with a timed drill: https://fifteen-minute-fix.lovable.app\n\n#ITSupport #Two #Three\n\n© 2027 Kayle McCarthy, 15-Minute Fix. Please don't re-upload."},
 "skool":{"title":"...","post":"A short practice question on the same topic."},
 "scenes":[{"chapter":"Two words","title":"Short heading","kind":"points","beats":[{"say":"...","show":"..."}]}]}
```

## Check before committing

Put the new file's path at the end. It prints `OK`, or what to fix.

```sh
python3 -B queue_tool.py verify queue/YYYY-MM-DD-short-topic.json
```

GitHub runs the same check on the pull request and also tests that the text fits on screen. If that check is red, fix the file and push again. No check can tell whether the facts are right, so the owner must read them.
