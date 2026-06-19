# Launch walkthrough — every step, in order

Hi Jess 👋 — follow this top to bottom. Don't worry about doing it all in one sitting. The order is chosen so the **easy, high-impact stuff comes first** and the video (the only big time sink) comes last. You can "soft launch" with just Phases 1–3 and add the video later.

Time estimate: Phases 1–4 ≈ 1.5 hours total. Phase 5 (video) ≈ 2–3 hours.

A "minimum launch" = **Phase 1 + 2 + the Reddit post in Phase 6.** Everything else is upside.

---

## Phase 0 — Get the project onto your computer (5 min)

1. In this chat, click the **WSF-Rankings.zip** card and save it.
2. Find it in your **Downloads**, double-click to unzip. You'll get a folder called `wsf-rankings`.
3. Drag that folder to somewhere easy, like your **Desktop**. That's your project. Done.

> Everything below refers to files inside that folder (especially the `launch/` subfolder — it has all your copy, thumbnails, and the video script).

---

## Phase 1 — Download your video assets from Higgsfield (5 min)

You generated two things on Higgsfield that live in your account, not in the folder. Grab them now:

1. Open Higgsfield → your **media library / generations**.
2. Download the **voiceover** (the ~1:45 "Mark" narration MP3). Save it into your `wsf-rankings/launch/` folder and rename it `narration.mp3`.
3. Download your **favorite thumbnail** (the AI ones — "DID IT BEAT THE MARKET? / NO" etc.). Save it into `wsf-rankings/launch/` too. Pick ONE as your main.

---

## Phase 2 — Put it on GitHub (30 min) — the most important step

This is what makes you look legit. We'll use **GitHub Desktop** (a friendly app — no scary command line).

1. **Make a GitHub account** (free): go to github.com → Sign up. Pick a clean username (this becomes part of your public link).
2. **Install GitHub Desktop**: go to desktop.github.com → Download for macOS → install → open it → sign in with your new account.
3. In GitHub Desktop: **File → Add Local Repository** → choose your `wsf-rankings` folder.
   - If it says "this isn't a git repository," click **"create a repository"** when prompted (just say yes).
4. You'll see a list of files. At the bottom-left, type a summary like `Initial release` and click **Commit to main**.
5. Click **Publish repository** (top bar).
   - Name it whatever you launch under (e.g. `openfactors`).
   - ⚠️ **UNCHECK "Keep this code private"** so it's public.
   - Click **Publish**.
6. Click **"View on GitHub"** — that's your live, public repo link. 🎉 Copy that URL; you'll paste it everywhere.

> The `.gitignore` I set up automatically keeps junk (the big `.venv`, caches, logs) OUT of the upload. You don't have to do anything.

**Add screenshots (makes the page pop):**
7. Open the dashboard: in your folder go to `viewer/` and double-click `index.html` (it opens in your browser with demo data).
8. Take 2–3 screenshots (press **⌘+Shift+4**, drag a box): the dashboard, a stock's detail panel, and the backtest chart (open `data/backtest.png`).
9. On your repo's GitHub page, click `README.md` → the pencil ✏️ (Edit) → drag your screenshots into the text → Commit. Done.

---

## Phase 3 — Publish the write-up (30 min) — your "home base" link

1. Go to **substack.com** (free) → Sign up → create a publication (any name).
2. Click **New post**.
3. Open `launch/CASE_STUDY.md` in TextEdit, copy everything, paste it into the Substack editor. (Substack formats the headings automatically.)
4. Replace **[link to the repo]** with your GitHub URL from Phase 2.
5. Drag in the backtest chart image (`data/backtest.png`) where it fits.
6. Click **Publish**. Copy the post's URL — that's your write-up link.

> Prefer not to start a newsletter? Use **Medium.com** or **dev.to** the same way. Any of them works.

---

## Phase 4 — Drop your real links into the copy (5 min)

Open these three files and find/replace the placeholders with your actual links:
- `launch/CASE_STUDY.md`, `launch/LAUNCH_KIT.md`, `launch/YOUTUBE.md`
- Replace `[REPO LINK]` → your GitHub URL
- Replace `[WRITE-UP LINK]` → your Substack URL

(Just do it in TextEdit; save.)

---

## Phase 5 — Make the video (2–3 hours) — optional, do it last

You already have the script and the voiceover. You just need screen footage + assembly.

1. **Record the screen** (free, built into your Mac): press **⌘+Shift+5** → "Record Selected Portion" → draw a box → Record.
   - Record the dashboard (`viewer/index.html`): slowly scroll the rankings, click into 2 stocks.
   - Record the backtest report (`data/backtest.html`).
   - Follow the shot list in `launch/VIDEO_SCRIPT.md` — it tells you exactly what to show for each line.
2. **Edit** (free app: **CapCut** for Mac — download from capcut.com):
   - New project → import your `narration.mp3` and your screen recordings.
   - Drag `narration.mp3` onto the timeline first. Then lay screen clips above it, matching each scene to the words.
   - Add the on-screen text captions from the script (big and bold).
   - Add quiet background music (CapCut has free tracks) at low volume.
   - Export at **1080p**.

---

## Phase 6 — Upload & post (45 min)

**YouTube:**
1. Go to **studio.youtube.com** → **Create → Upload video** → select your exported video.
2. Open `launch/YOUTUBE.md` and copy the **title**, **description**, and **tags** into the fields. Paste the **chapters** into the description (keep the `0:00` line).
3. **Custom thumbnail:** click "Upload thumbnail" and pick your Higgsfield thumbnail. *(If you don't see that button, YouTube needs your account verified — go to youtube.com/verify, enter your phone, then come back.)*
4. Set **"No, it's not made for kids."**
5. Set visibility to **Unlisted** first, watch it once, then switch to **Public.**
6. Post the **pinned comment** from `YOUTUBE.md`.

**The launch posts (this is what drives traffic):**
7. Open `launch/LAUNCH_KIT.md` — it has ready-to-paste copy for each. Post in this order, spaced over a few days:
   - **Reddit**: r/algotrading first (they love honest backtests), then r/investing. Read each sub's rules; some need "flair."
   - **Hacker News**: submit as **Show HN** with the title from the kit.
   - **LinkedIn**: paste the LinkedIn post; put the link in the first comment (LinkedIn favors that).
   - **X/Twitter**: post the thread.

---

## The golden rules (don't break these)
- **Never** say it makes money or beats the market — the honest "it doesn't" is your whole edge.
- Keep the **"not investment advice"** line on everything (it's already in all the copy).
- **Don't name** the site you cloned — the copy is already anonymized; keep it that way.
- Reply to comments, *especially* critical ones. Engaging honestly builds your reputation faster than the project itself.

---

## If you only do three things today
1. Phase 2 (GitHub repo public).
2. Phase 3 (write-up on Substack).
3. The Reddit post from Phase 6.

That's a real launch. The video and the rest can follow. You've got this. 🚀
