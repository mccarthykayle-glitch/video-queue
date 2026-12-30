# Video queue

Makes and sends one YouTube Short a day for [15-Minute Fix](https://fifteen-minute-fix.lovable.app). No paid tools and no AI credits.

| When (South Africa) | What happens |
|---|---|
| About 15:17 | GitHub makes the next due video in `queue/`, publishes it under Releases and adds it to `feed.xml`. |
| Within about 15 minutes | A Zapier Zap sees the feed and posts the video on YouTube. |
| About 18:23 | GitHub checks the channel and sends the matching Skool post as an issue, which GitHub emails to the owner. |

GitHub can start these jobs late when it is busy.

**Add a video:** copy `ask-claude.txt` into Claude, then paste the script into **Issues > New issue > Queue a video**.
**Add a video with GitHub Copilot:** open [this codespace](https://codespaces.new/mccarthykayle-glitch/video-queue), paste `ask-copilot.txt` into Copilot Chat in Agent mode, then read the pull request and merge it when its check is green. Delete the codespace afterwards to save your free hours.
**Stop a video:** delete its file in `queue/` before its date.
**Skool** has no free way to post automatically, so that step is copy and paste.

`early/` holds Shorts already scheduled on YouTube for 3 to 16 January 2027. They only need their Skool posts.

© 2027 Kayle McCarthy. All rights reserved.
