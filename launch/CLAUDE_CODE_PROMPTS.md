# Claude Code prompts (copy-paste)

Run Claude Code **from inside your `wsf-rankings` folder** (open Terminal, `cd` into the folder, type `claude`). Then paste any of these. Order matches the launch walkthrough.

> Reminder of the split: Claude Code is great for the GitHub/file/code steps. The login + publish + posting steps (Higgsfield download, Substack, YouTube upload, Reddit/LinkedIn/X) still need you — keep those in your own hands.

---

## 1. Publish the repo to GitHub  ⭐ (the big one)

```
Publish this folder as a public GitHub repo. Check whether the GitHub CLI (gh) is
installed and authenticated; if not, walk me through `gh auth login`. Then: git init,
confirm .gitignore is excluding .venv/.cache/logs, commit everything, create a PUBLIC
repo called "openfactors" under my account, push, and print the repo URL.
```

If `gh` isn't installed, it'll tell you to run `brew install gh` first (or it can do it).

---

## 2. Drop your real links into all the launch copy

After your repo + write-up are live, paste this (replace the two URLs first):

```
Find every placeholder link in the launch/ folder — anything in square brackets like
[REPO LINK], [WRITE-UP LINK], [link], or [link to the repo] — across CASE_STUDY.md,
LAUNCH_KIT.md, and YOUTUBE.md, and replace them with:
  repo URL     = https://github.com/<you>/openfactors
  write-up URL = https://<your-substack-post-url>
Show me a summary of every change you made.
```

---

## 3. Pull your Higgsfield assets into the folder (optional)

If you copy the download URLs of your voiceover and thumbnail from Higgsfield:

```
Download these two files into the launch/ folder using curl:
  <paste voiceover URL>  -> save as launch/narration.mp3
  <paste thumbnail URL>  -> save as launch/thumbnail.png
Confirm the file sizes look right.
```

---

## 4. Build a video rough-cut with ffmpeg (after you record the screen clips)

Record the dashboard/chart clips first (⌘+Shift+5), drop them in a `clips/` folder, then:

```
Install ffmpeg if needed (brew install ffmpeg). I have launch/narration.mp3 (~1:45
voiceover) and screen-recording clips in ./clips. Build a 1080p YouTube rough cut:
concatenate the clips in filename order, scale/pad them to 1920x1080, use narration.mp3
as the audio track and trim the video to the narration length. Read launch/VIDEO_SCRIPT.md
and burn in the big on-screen captions at roughly the scene timecodes. If I add
launch/music.mp3, mix it under the voice at ~15% volume. Export launch/video_rough.mp4
and tell me where the caption timing will need manual nudging.
```

> This gives you a solid **rough cut**. For precise caption timing, CapCut is easier — but this gets you 80% of the way automatically. (Free music: YouTube Studio Audio Library, or CapCut's built-in tracks.)

---

## 5. Run the live pipeline / refresh the data (anytime)

```
Set WSF_SEC_UA to "Jess <your-email>" as an environment variable for this session.
Then run a quick test with WSF_LIMIT=25 python run.py. If it works, run the full
python run.py and python run_backtest.py. Open data/stocks.json and data/backtest.html
and summarize the top 10 by conviction and how the price composite did vs SPY.
```

---

## 6. Rename the project (if you don't want "OpenFactors")

```
I want to rename this project from "OpenFactors" to "<YOUR NAME>". Do a careful
find-and-replace of the public-facing name in README.md, the viewer (viewer/index.html
title and header), and the launch/ docs — but DON'T touch internal code identifiers
(the wsf_ variable/function names or env vars). Show me what changed.
```

---

### What Claude Code can't do (do these yourself)
- Log into Higgsfield, Substack/Medium, YouTube, Reddit, LinkedIn, or X.
- Record your screen or do creative video editing.
- Post anything public under your name — always you.
