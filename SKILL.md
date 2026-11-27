---
name: beamtopia
description: Make a 12-15 minute faceless GTA 6 long-form video in the "Beamtopia" look proven on "Is GTA 6's Map Actually Bigger Than GTA 5's? I Timed It" (12:45, 2026-11-16). That means the ElevenLabs Dan voice (never Isaac, which is the Titus voice), the user's purple-pink gradient on captions, motion graphics and the X-post background (X Posts theme `pp`), a numbered countdown of "tests" that each end on a stopwatch readout, lots of motion graphics, no pop-up punch words, a b-roll mix of about 50% clips, 30% images and 20% real X posts, and a characterless thumbnail built from an official 4K Rockstar still. "Beamtopia" is the user's keyword for this skill, so use it whenever they say "Beamtopia" in any capitalisation, or ask for another long-form "like the map timed one" or "in the purple-pink look", even if they never say "skill". For the Titus channel's orange banner look use titus; for the BreeZe neon look use gtav2; for "10 Things" use gtav1.
---

# Beamtopia: purple-pink GTA 6 long-form

Proven on **"Is GTA 6's Map Actually Bigger Than GTA 5's? I Timed It"** in `D:\GTA6\GTA6 Map Timed` (12:45, 1080p30, -15.9 LUFS, 716 MB, 2026-11-16). It runs on the gtav2/titus pipeline: script, ElevenLabs voice, word timings, an EDL in `edit.py`, Python-rendered graphics, a Premiere XML and a preview. The shipped tools are in `assets/template_tools/`.

## The user's rules (said in chat, 2026-11-15)

1. **Voice: ElevenLabs Dan `XA3P1cj7XJexe6Zq0ATX`** at his natural pace (`TEMPO = 1.0`, about 175 wpm). Isaac belongs to Titus only: "change the VA because we use this VA for the Titus". On a new ElevenLabs account, Dan returns `voice_not_found` until he is added from the shared voice library. The API key only ever lives in `ELEVENLABS_API_KEY` inside one command; never write it to a file or memory.
2. **Colours come from the user's gradient**, `assets/bg_purple_pink.png` (deep indigo, purple, magenta, coral). They go on captions, headlines, the chapter HUD, number cards, readouts and every motion graphic. In `gfx.py`:
   - `PINK (232,68,166)`, `VIOLET` (coral) `(255,136,150)`, `PANEL (26,6,66)`;
   - card tint `(118,25,147)` to `(26,6,66)`;
   - "bad" `(236,44,92)`, "good" peach `(255,168,128)`;
   - `pill()` switches to dark `(30,6,60)` text on light fills by itself.
   Highlighted words use the magenta-to-coral gradient.
3. **X posts sit on the gradient**: X Posts tool theme `pp` (`assets/xposts/xpost.py`, `background_pp`, which reads `PP_BG`). Copy the PNG to that path.
4. **No pop-up words, not even inside a graphic.** The user circled a big "REBUILT" and said "Dont add any texts like these". The v1 frame check still caught a centred "YES." inside the verdict graphic, so the answer moved into its headline ("bigger? yes."). Captions, top headlines, number cards, readouts and pills are fine, and so are zoom punches, since they're motion, not text.
5. **B-roll mix: about 50% clips, 30% images, 20% X posts.** `python edit.py` prints it; v1 shipped at 52/28/20. Full-frame `g_*` graphics are counted separately.
6. **"Do more motion graphics"**: v1 had 14 full-frame `g_*` graphics and 12 `mg_*` side overlays.
7. **Ask before the ~35-minute render chain, before any thumbnail work, and before export.** Never export without a clear yes in chat. Check memory for newer rules too (for example 60 fps on GTA long-form).

## Workflow

### 1. Script (`script.md`)
- **Structure:** a countdown of 10 tests:
  - `p01` cold open, `p01b` promise;
  - `p02`–`p11` are tests #10 to #1;
  - `p12` is the verdict and outro.
- **Each test** ends "Stopwatch, test N: …" and gets a readout.
- **Length:** about 2,200 words, which comes to roughly 12:45 at Dan's pace.
- **Sections:** keep `## Stopwatch readouts` and `## Facts used`.
- **Posts:** name the source in the voice ("Game Informer says…") wherever an X post will go.
- **Honesty:** label estimates as estimates. When the game isn't out yet, frame "I timed it" honestly: GTA 5 runs, Rockstar's own numbers, and a promise to time it for real on launch day.

### 2. Voice
- `python -I tools/gen_vo.py [pNN ...]` records the script. It calls `~/.claude/skills/creed-short/scripts/make_hook.py`, which is another skill and isn't included here.
- `build_vo.py` then levels the takes and joins them (`GAP 0.18, LEAD 0.25, TAIL 0.10, TEMPO 1.0`).
- `rebuild.py vN` is the one-command re-voice and rebuild. It also writes the chapter times into `upload.txt`.

### 3. Edit
Copy `assets/template_tools/` into `<project>/tools`, then set `ROOT` in `edit.py`, `rebuild.py`, `finds.py` and `thumb_nochar.py`, and the footage paths in `src.py`.

**Tables in `edit.py`:**
- `EDL`, plus the fill pools `POOL` and `POOL5`. GTA 5 lines refill only with GTA 5 footage.
- `CARDS`; `READOUT {n: (label, value)}`; `CAPS`; `PILLS`; `LIKES`.
- `STAMPS = []`. Keep it empty.
- **Posts:** `XPOSTS` and `XP_AT` as `(paragraph, start cue, name, end cue)`. Aim for 3.5–8 s per post, and give two slots of the same post different names, or the render overwrites one.
  - Find posts with WebSearch and `allowed_domains: ["x.com"]`.
  - Add `{id, highlight}` to `X Posts/posts.json` and run `node fetch_posts.mjs <ids>`.
  - Check every highlight phrase appears in the fetched text.
- **Images:** `IMG_SHARE 0.34`, `STILL_TAGS` and `PARA_STILLS`. `add_images()` uses official stills, or frame grabs on GTA 5 lines.

**`render.py`** draws the full-frame `g_*` graphics, cards and posts. `meter(n)` draws the stopwatch readout:
- it starts at `WATCH_CUE` and lasts `min(3.4, next card - 0.02 - start)`, so it's always gone before the next number card;
- long values shrink to fit the panel (v1's "2× LOS SANTOS" ran past the edge);
- panels are nearly opaque (`fill_a=252`), because bright road signs in the footage showed through.

**`more.py`** draws the captions, headlines, HUD, glitches and `mg_*` overlays. Every overlay fades out over any `xp_` or `g_` span (`POSTS`).

**The rest:**
- `build.py` writes the Premiere XML and the sound design;
- `music_bed.py` lays one royalty-free bed per section, about 12 dB under the voice;
- `preview.py` renders the 720p preview, or the 1080p final with `FINAL=1`.

### 4. Render as a detached process
A background job dies when the Claude session closes. The v1 preview was lost twice that way. Start every long render as its own Windows process, then wait on its log:

```powershell
$py = (Get-Command python).Source; $root = 'D:\GTA6\<Project>'
$cmd = "cmd.exe /c `"`"$py`" -I `"$root\tools\preview.py`" `"<out>.mp4`" > `"$root\work\preview.log`" 2>&1`""
Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{ CommandLine = $cmd; CurrentDirectory = $root }
```
```bash
until grep -q "^-> \|Traceback" work/preview.log; do sleep 30; done   # run_in_background
```
- **Final export:** run the same command with `set FINAL=1&& ` in front of the Python call. It takes about 25 minutes and gives 1080p with no watermark.
- **Order:** `edit.py`, then `render.py pngs`, `render.py`, `more.py pngs`, `more.py render`, `flashcheck.py`, `build.py`, the XML check and finally `preview.py` (see `rebuild.py`).
- **Colour change:** delete `anim/cap_* tag_* quote_* pill_*` first, because those PNGs are cached by name.

### 5. Check before sending
1. `flashcheck.py` and the XML check must both report **0 problems**.
2. Run `python -I assets/thumb/sheet.py <preview> <outdir>` after updating `SHOTS`. It makes sheets of about 40 frames: the cold open, posts, images, every card, every readout, the verdict and the outro. Look for:
   - pop-up words;
   - colours outside the gradient;
   - overlays on top of posts;
   - clipped readout values;
   - readouts touching the next card.
3. Pull full-size frames of anything that looks off.
4. Fix it in `render.py` and re-render only those jobs (`python -I tools/render.py m_1 … m_10 g_verdict`). The XML doesn't change if the names and timings stay the same.
5. Send the preview. After a yes, export and report the length, size and loudness (`ffmpeg -af ebur128`).

### 6. Thumbnail
**What the user accepted** after six rounds was a thumbnail with no character, built by `assets/thumb/thumb_nochar.py natural`:
- Rockstar's official 4K still `Vice_City_15` (the skyline over the marina);
- a gentle grade only: saturation 1.24, contrast 1.05, and gtathumb's light sharpening;
- "35 MIN?" in yellow with "I TIMED IT" in white (`draw_title` with `widths [1.0, 0.5]`);
- the official GTA VI logo bottom-left.

`night` is an alternative on `Vice_City_27`. The script needs the gtathumb skill's `make_thumb.py`.

**Rejected, so don't repeat:**
- **AI renders of Rockstar's characters (Jason, Lucia).** Don't make them at all, since they copy Rockstar's characters. If AI is wanted, use an original character only.
- **The cheap model:** Nano Banana 2 at 1K came out soft, and its "illustrated map with a character" looked bad.
- **A cutout:** an official character still cut out with GrabCut and placed over a city skyline was called "bad".
- **Heavy upscaling:** OpenCV `detailEnhance`, CLAHE and extra unsharp gave crunchy HDR halos ("bg photo looks horrible"). Native 4K stills need no upscaling at all.
- **A code-drawn stopwatch** on top of the photo: the user asked for it to be removed.

**Higgsfield:** pre-check the cost every round, report the spend and the balance, and check `transactions` whenever the balance drops more than expected.

### 7. Upload text (`upload.txt`)
- **Title** plus 2 backups that put a number in front.
- **Description:**
  - a 2-sentence pitch;
  - chapters, filled in by `rebuild.py`;
  - a comment question;
  - sources and footage credits;
  - "Posts shown on screen: @…";
  - music credits;
  - 3 hashtags.
- **About 15 tags.**
- **A THUMBNAIL line** naming the file to upload.

When asked, paste the title, description and tags ready to copy, in code blocks.

## Files
- `assets/template_tools/`: every tool as shipped on the map video.
- `assets/xposts/`: `xpost.py` (themes `vi`, `tb`, `pp`, `blue`, `neon`) and `fetch_posts.mjs`. It uses X's public embed endpoint, with no login.
- `assets/thumb/`: `thumb_nochar.py` (the thumbnail) and `sheet.py` (the frame check).
- `assets/bg_purple_pink.png`: the user's gradient.

**Not included, so it isn't published:** footage, Rockstar stills and logos, music, voice files and fonts. Bring your own, and credit Rockstar Games and the post authors in the description.
