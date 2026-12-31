# Video queue

Makes and sends one YouTube Short a day for [15-Minute Fix](https://fifteen-minute-fix.lovable.app). No paid tools. The daily script uses your Copilot plan's monthly AI credits.

**New here? Read [PROCESS.md](PROCESS.md):** the whole process, start to finish. AI agents read [AGENTS.md](AGENTS.md).

**Website:** [mccarthykayle-glitch.github.io/video-queue](https://mccarthykayle-glitch.github.io/video-queue/) (the page is `index.html`; it lists new videos by itself)

**Watch:** [Kayle McCarthy on YouTube](https://www.youtube.com/@kaylemccarthy9648)

**Second project:** [First Door SA](property/README.md), free help for first-time home buyers in South Africa. It has its own queue, website and workflows 18 to 20.

**Submit a request** (these forms only work for the owner of this repository): [Queue a video](https://github.com/mccarthykayle-glitch/video-queue/issues/new?template=queue-a-video.yml) or [Send Jarvis a request](https://github.com/mccarthykayle-glitch/video-queue/issues/new?template=ask-jarvis.yml)

| When (South Africa) | What happens |
|---|---|
| About 06:41 | GitHub Copilot writes one new script from `topics.txt`, it is checked and committed to the end of `queue/`, and GitHub emails you the words. |
| About 15:17 | GitHub makes the next due video in `queue/`, publishes it under Releases and adds it to `feed.xml`. |
| Within about 15 minutes | A Zapier Zap sees the feed and posts the video on YouTube. |
| Early morning | GitHub makes the next due tutorial (up to about 14 minutes) in `tutorials/queue/`, and Zapier posts it. |
| About 03:17 | GitHub sends you one tutorial topic and a request to paste into free Claude. Your answer goes in a form and joins the queue by itself. |
| About 07:21 | Copilot writes one long tutorial, until ten are waiting, and GitHub emails you the words. |
| About 18:23 | GitHub checks the channel and sends the matching Skool post as an issue, which GitHub emails to the owner. |
| About 08:33 on Monday, Wednesday and Friday | GitHub sends you an IT challenge from `engagement.json` to copy into Skool or LinkedIn. |
| About 19:11, once you switch it on | GitHub adds a question under each new video and lists viewer comments for you to answer. |

GitHub can start these jobs late when it is busy.

**Add a video:** copy `ask-claude.txt` into Claude, then paste the script into **Issues > New issue > Queue a video**.
**Add a video with GitHub Copilot:** open [this codespace](https://codespaces.new/mccarthykayle-glitch/video-queue), paste `ask-copilot.txt` into Copilot Chat in Agent mode, then read the pull request and merge it when its check is green. Delete the codespace afterwards to save your free hours.
**Had a software problem yourself?** Fill in **Issues > New issue > Report a software problem**. It goes to the top of `topics.txt`, so the next daily script is about it. The form is public.
**Long tutorials:** fill in [Queue a tutorial](https://github.com/mccarthykayle-glitch/video-queue/issues/new?template=queue-a-tutorial.yml). One line is a topic, which Copilot writes next. For your own script, copy `ask-claude-daily.txt` into Claude, with your topic, and paste the whole answer. GitHub also sends you this request every day; disable workflow 16 to stop that. Topics wait in `tutorial-topics.txt`. To stop a tutorial, delete its file in `tutorials/queue/` before its date. To pause them all, disable workflow 12.
**Choose what Copilot writes about:** edit `topics.txt`. It takes the top line each day. When the list is empty it picks its own topic.
**Pause the daily script:** Actions > 5. Write tomorrow's script > ... > Disable workflow.
**Post without Zapier:** the code is here but switched off. Read `YOUTUBE.md` before turning it on.
**Stop a video:** delete its file in `queue/` before its date.
**Payments:** kept in the owner's private repository, never here.
**Change your PayPal link:** put your PayPal.Me link in `paypal.txt`. It then goes into new video descriptions and the Sponsor button.
**Skool** has no free way to post automatically, so that step is copy and paste.

The queue posts every day from 1 January 2027.

`early/` holds Shorts already scheduled on YouTube for 3 to 16 January 2027. They only need their Skool posts. The queue makes no video on those days.

© 2026-2027 Kayle McCarthy. All rights reserved. This code is public to view, not open source: see [LICENSE](LICENSE). The [safety check](SAFETY-CHECK.md) is the one part anyone may use, under the MIT licence. Other people's software is listed in [THIRD-PARTY.md](THIRD-PARTY.md). Read [PUBLISHING.md](PUBLISHING.md) before you publish anything.
