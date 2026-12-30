# How the whole process works

One idea becomes a video, a Skool post, a comment and a conversation. GitHub does the repeating work. You check facts, talk to people and paste into Skool.

```mermaid
flowchart TD
  T[topics.txt] -->|06:41, Copilot writes| Q[queue/]
  R[Your request] --> J[Jarvis opens a pull request] -->|you merge| Q
  Q -->|15:17, GitHub makes the video| F[feed.xml]
  F -->|Zapier| Y[YouTube Short]
  Y -->|18:23| S[Skool post sent to you]
  Y -->|19:11, when switched on| C[Question under the video]
  C --> V[Viewer comments listed for you]
  E[engagement.json] -->|Mon, Wed, Fri 08:33| P[IT challenge sent to you]
```

Times are South African. GitHub can be late when it is busy.

## Your part: about 15 minutes a day

1. **Read the new script** that GitHub emails you. It posts publicly on its date and no check can tell if its facts are right. To stop it, delete its file in `queue/`.
2. **Paste the Skool post or challenge** into a group where IT is on topic. Read the group's rules first.
3. **Answer people** on YouTube, Skool and LinkedIn in your own words.
4. **A day after a challenge**, reply to it with the answer you were sent.

## The parts

| Part | Where | Status |
|---|---|---|
| Daily script | workflow 5 | On |
| Daily Short | workflow 1, then Zapier | On from 1 January 2027 |
| Skool post for each Short | workflow 2 | On. You paste it |
| IT challenges | workflow 8 and `engagement.json` | On. You paste them |
| YouTube comments | workflow 9 | **Off until you do the setup below** |
| Requests to Jarvis | workflow 10 and `requests/` | On. You start the agent |
| Payment records | The owner's private repository | On |
| Health check | workflow 0 | On. Every morning at 06:07 |
| Safety check | workflow 17 | On. Every morning at 06:23, and on every pull request |
| Long tutorials | workflows 12 and 13, then Zapier | On from 3 January 2027. Claude's own "Daily YouTube tutorial" task makes a second one a day if your Claude plan continues, so turn that task off |

## Switch on YouTube comments (once)

GitHub needs your permission to comment as your channel. It is free and does not need the upload audit.

1. Follow steps 1 to 3 in [YOUTUBE.md](YOUTUBE.md). Use both scopes in step 2. Google may warn that the app is not verified. It is your own app, so check that it shows your project's name before you go on.
2. In **Settings > Secrets and variables > Actions > Variables**, add `YOUTUBE_COMMENTS` with the value `on`.
3. Go to **Actions > 9. YouTube comments > Run workflow** to try it.

It then runs once a day:

- It adds **one** question under each new 15-Minute Fix video, Shorts and tutorials. It skips videos where you have already commented.
- A Short from the queue gets its own practice question. Other videos get the general text in `engagement.json`. To write your own for one video, add its ID under `videos`.
- It lists links to new viewer comments in one issue. It never answers for you, because people came to talk to you.
- It cannot pin a comment. Do that in the YouTube app.

**To stop it:** delete the `YOUTUBE_COMMENTS` variable.

## Send Jarvis a request

1. [Fill in the request form](https://github.com/mccarthykayle-glitch/video-queue/issues/new?template=ask-jarvis.yml). GitHub saves it as a file in `requests/`.
2. Open [a codespace](https://codespaces.new/mccarthykayle-glitch/video-queue). In Copilot Chat choose **Agent** and send: `Read AGENTS.md, then do the oldest request in requests/`
3. Read the pull request. Merge it if you are happy.
4. Delete the codespace to save your free hours.

**The GitHub connection (MCP):** `.vscode/mcp.json` connects the agent to GitHub's own MCP server, so it can read issues and open pull requests. The first time, open that file, press **Start** or **Auth** above `github`, and sign in to GitHub. No key is stored here.

## Use it with a Claude Project

1. In Claude, make a Project called **Jarvis**.
2. Add this repository to the Project's knowledge from GitHub. If you do not see that choice, upload `AGENTS.md`, `PROCESS.md` and `engagement.json`.
3. Put this in the Project instructions: `Follow AGENTS.md. Give me finished files that I can paste into GitHub.`

Sync or upload again after big changes, because the Project keeps a copy.

## If something goes wrong

**Start here:** open **Actions > 0. Health check**. Green means that the code and the queued scripts work, and so does the channel feed unless there is a yellow warning, "YouTube was not checked". It runs every morning and you can press **Run workflow** at any time. It never posts anything.

**"Exit code 1"** only means that some command stopped early. The reason is in the few lines above it. Open the red run, click the red step and copy those lines, not the list of files. Then press **Re-run failed jobs** once. If it fails again, send Jarvis a request with the copied lines, after removing anything private.

| Problem | What to do |
|---|---|
| No video today | **Actions > 1. Make today's video**: open the red run and read the last lines |
| Video made but not on YouTube | Look in Zapier. The video file is under **Releases**, so you can post it by phone |
| "could not save the change to GitHub" | Other jobs were saving at the same time. Press **Re-run failed jobs** |
| "YouTube's channel feed is not answering" | YouTube refused for about 15 minutes. This is not a fault in the code. In the health check you can ignore it. For another job, wait an hour or two, then open the workflow and press **Run workflow** (not Re-run, which uses an old copy) |
| Comments job is red, "invalid_grant" | The Google permission has ended. Make a new refresh token (YOUTUBE.md, step 2) |
| Comments job is red, "commentsDisabled" | Turn on comments for that video in YouTube Studio |
| Two uploads missing on one day | Zapier allows five YouTube uploads in 24 hours. It tries again every three hours |
| No new script | The free Copilot credits may be used up. It tries again each day |
| You want a pause | **Actions**, open the workflow, press **...**, then **Disable workflow** |

## Cost

GitHub Actions is free for a public repository. The daily script uses your Copilot plan's monthly credits, codespaces have a monthly free limit, and posting uses your Zapier plan's tasks.

## The code

| File | What it does |
|---|---|
| `queue_tool.py` | `make` builds the day's video, `skool` sends the Skool post, `write` and `accept` handle Copilot's script, `add` queues your own, `verify` checks scripts, `upload` posts from GitHub (off) |
| `make_video.py` | Turns one script into a video with a voice, captions and pictures |
| `tutorial.py` | The same steps for one long tutorial a day: `make`, `write`, `accept`, `add`, `daily`, `verify`, and `preview` to make a video without posting |
| `engagement.py` | `post` sends a challenge, `comments` handles YouTube comments, `request` saves a Jarvis request, `check` only reads the channel |
| `paypal.py` | Reads the public PayPal.Me link in `paypal.txt` |
| `test_*.py` | Tests that run in the health check |

Each file in `.github/workflows/` says when one of these commands runs. Files that record what has been done, such as `state.json`, stop anything from being sent twice.
