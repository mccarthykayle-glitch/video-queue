# Post to YouTube from GitHub, without Zapier

**Today:** a free one-action Zap posts each video. Leave it that way until Google has approved your project.

**Why wait:** YouTube locks videos as private when they are uploaded by a new project that Google has not audited. A locked video cannot be appealed. It has to be uploaded again another way.

Google Cloud, the audit and GitHub Actions on a public repository are free for this. If Google asks for a card, you do not need to turn on billing for the YouTube API.

## 1. Make the Google project
1. At https://console.cloud.google.com make a project and enable **YouTube Data API v3**.
2. Set up the OAuth consent screen as **External**, then publish it to **In production**. In testing mode, sign-ins stop working after 7 days.
3. Create an OAuth client of type **Web application**. Add `https://developers.google.com/oauthplayground` as a redirect address.

## 2. Get the refresh token
1. Open https://developers.google.com/oauthplayground. In its settings, tick **Use your own OAuth credentials** and enter your client ID and secret.
2. Enter these two scopes with a space between them: `https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.force-ssl`. The second one is for comments. Authorise them with the Google account that owns the channel, and exchange the code for tokens.

## 3. Save them in GitHub
Go to **Settings > Secrets and variables > Actions** and add three **secrets**: `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`. This repository is public, so never put them in a file, an issue or a chat.

For comments you can stop here: add the **variable** `YOUTUBE_COMMENTS` with the value `on`. Steps 4 and 5 are only for uploads.

## 4. Ask Google for the audit
Fill in https://support.google.com/youtube/contact/yt_api_form and wait for approval. Describe it truthfully: a private tool that uploads your own videos to your own channel.

## 5. Switch over, only after approval
1. In Zapier, turn off **Post new queue videos to YouTube**.
2. In the same GitHub settings page, open **Variables** and add `YOUTUBE_VIA` with the value `github`.

GitHub then posts each video after it is made and reports it in an issue. To go back, delete `YOUTUBE_VIA` and turn the Zap on again.
