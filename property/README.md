# First Door SA

Free help for South Africans who are struggling to buy a first home: a website, a blog of short guides, an app that you can install, and one YouTube Short a day.

**Website and app:** https://mccarthykayle-glitch.github.io/video-queue/property/

| When (South Africa) | What happens |
|---|---|
| About 03:13 | GitHub makes the next due video in `queue/`, adds it to `feed.xml`, and refreshes the website. |
| Soon after | Zapier sees the feed and posts the video, once it is connected to the First Door SA channel. |
| About 07:47 | If fewer than ten scripts are waiting, Copilot writes one and GitHub emails it to the owner. It posts two days later at the earliest. |

GitHub can start these jobs late when it is busy.

## Add your own

1. Copy [ask-any-ai.txt](ask-any-ai.txt) into ChatGPT, Gemini, Manus or Claude, and type your topic in it.
2. Paste the answer into [this form](https://github.com/mccarthykayle-glitch/video-queue/issues/new?template=queue-a-property-script.yml).

**Stop a video:** delete its file in `queue/` before its date. **Stop everything:** disable workflows 18 and 19 under Actions.

## Keeping it true

- `data/facts.json` holds every fact, with its source and the date it was checked. An AI script is refused if it has an amount that isn't in the facts it names.
- That check can't tell whether a sentence is wrong or misleading, so the owner reads each new script.
- Copilot stops when a fact is more than 120 days old. Check the sources, then change the dates. Transfer duty can change every year around April.
- The rate on the calculator (`index.html`) and the duty bands (`app.js`) must be updated by hand.

## Files

`tool.py` does the work. `data/guide.html` is the page design for a guide. `data/channel.txt` holds the YouTube address. `done/`, `guides/`, `feed.xml` and `sitemap.xml` are written by the jobs.

© 2026-2027 Kayle McCarthy. All rights reserved: see [LICENSE](../LICENSE). General information, not financial, tax or legal advice.
