# Daily reel run (@verses.of.wisdom)

Two reels a day. From 11 Dec 2026 (Davood) the daily order (Perth) is: reel 12:00, reel 18:00, carousel 21:00, story after each. Each day takes 3 verses: 1st = 12:00 reel, 2nd = 18:00 reel, 3rd = carousel. Compare reach per reel after a week (around 18 Dec) to decide on a third reel. (4 to 10 Dec ran one reel at 18:00; 2 to 3 Dec ran two reels and two carousels.)
Review the schedule with data around 2 Jan 2027 (Davood asked for a one-month assessment).
Each run (12:00 and 18:00 scheduled tasks) publishes ONE reel, then pre-builds the reel for the same slot tomorrow. Davood approved the format on 2 Dec 2026.

## 1. Pick the verse
- Open `/mnt/project-files/sequence/quran-sequence.md` (shared with the carousel thread; it is the source of truth).
- Each day takes 3 verses in posting order: 12:00 reel, 18:00 reel, carousel.
- Before publishing, check the tracker: the verse before the reel's verse must already be under "Published" (a long verse can go out as several carousel parts, e.g. 2:102 in three parts on 9-10 Dec). If it is not, hold the reel, set a send_later reminder for 30 minutes later to check again, and publish once that verse is out, so posting order stays verse order.
- The 12:00 reel takes the day's 1st verse and the 18:00 reel the 2nd. If the tracker already lists a reel line for this slot, use it. Otherwise claim it: add `- S:V | reel | reel thread | <date> 12:00 or 18:00 AWST` under "Claimed, not yet published" and update "Next free verse". Never take a verse already claimed or published. Re-read the file about 10 s after writing it (network mount).

## 2. Text
Write `texts/S-VVV.json` with `{"arabic","english","farsi"}`:
- Arabic: Uthmani with full diacritics but NO pause marks (ۖ ۗ ۚ etc.) and NO dagger alif (write ذَلِكَ, هَؤُلَاءِ). Pause marks render as boxes.
- English: Sahih International, exactly (Ibrahim Walk reads this translation).
- Farsi: Fooladvand, with Persian ک and ی.
- Also add the film scenes (Davood 2 Dec; Arabic added 10 Dec): `"core": {"ar","en","fa"}`, `"insights": [{"title","ar","en","fa"} x3]` (ar written as "عنوان: نص", fa as "عنوان: متن"), `"lessons": [{"ar","en","fa"} x3]`, `"essence": {"ar","en","fa","question","question_ar","question_fa"}`. The Arabic is plain Modern Standard Arabic with no numbers in front. Keep each English line under about 35 characters and the Arabic and Farsi just as short. See texts/2-105.json for the model. Write them in the same plain, warm voice as the carousels.
- If the carousel thread already built this verse, copy its checked text from the Canva design (read-design). If tanzil.net is reachable, take the texts from there. Otherwise type them with great care.

## 3. Build
```
python3 -I tools/build_verse.py S V texts/S-VVV.json reels/S-VVV.mp4 <scratch dir>
```
It fetches Alafasy (verses.quran.com) and the Alafasy + Ibrahim Walk surah file (download.quranicaudio.com), locates the verse by cross-correlation, cuts Arabic then English, picks Pixabay scenery ($PIXABAY_API_KEY) and a background sound from the repo root, and renders 1080x1920 H.264/AAC.
- If it prints `ALIGNMENT UNSURE`, do not publish. Tell Davood in one short message.
- Look at frames (ffmpeg -ss 5 ... -frames:v 1) before publishing: text must fit inside the cards, and the scenery must show NO people, figures, statues or religious imagery. If it does, add the Pixabay id to BLOCK_IDS in build_verse.py and rebuild.
- Also save a cover JPEG: `ffmpeg -ss 3 -i reels/S-VVV.mp4 -frames:v 1 -q:v 3 reels/S-VVV.jpg`.
- Never commit raw recitation audio (Quran Foundation terms). Only the finished mp4/jpg go in the repo.
- Weekly review log: /mnt/project-files/reports/weekly-learnings.md. 7 Dec: recitation starts at 0.3 s to cut first-3-second skips; keep "you" question hooks. 14 Dec: two reels a day keep ~117-120 reach each (no split); favour personal hooks about the viewer's own worries and choices; blocked busy scenes 3254190, 3816482, 323350. 21 Dec: hooks that point to someone in the viewer's life (family, someone to pray for or rely on) drew the most shares; when the hook does that, make the call to action name that person (e.g. "Send this to someone you pray for.") instead of the generic share line. Scenery AVOID list now also covers benches, fences, flowers, pines, lamps, piers and poles. 29 Dec (Davood, corrected the same evening): the verse card (Arabic, English, Farsi) is on screen from the first frame; only the AUDIO is English first (Ibrahim Walk), then Alafasy, then the commentary cards over the bed. 2:159 and 2:160 went out with a separate English card first; from 2:162 the Arabic is visible from the start; build_verse.py sets order="en_first" by default (REEL_ORDER=ar_first restores the old order). First reel in the new order: 2:159, 29 Dec 12:00. 28 Dec: at least one reel a day (18:00 first) should use a hook that points at someone in the viewer's life, with the matching share line, where the verse allows it naturally; AVOID list also covers cacti, legs/feet, hikers, castles and buildings, kayaks, farms and huts, thistles and meadows.

## 4. Push and wait for Pages
`git add reels texts && git commit && git -c push.negotiate=true push origin main`.
GitHub Pages redeploys in 1 to 2 minutes. Check via `gh api repos/DaveMos0/verses-reels/pages/builds/latest` if allowed; otherwise wait about 2 minutes after the push. Public URL: `https://davemos0.github.io/verses-reels/reels/S-VVV.mp4`.

## 5. Publish (Windsor, connector `instagram`, account 17841414555876447)
- `execute_action` action `create_video_post` with `video_url`, `cover_url` (the jpg URL), `share_to_feed: true` and the caption. Argument name is `account`.
- Call it ONCE. Timeouts and "Application request limit reached" errors still publish. NEVER retry. Check later with get_data instead.
- Then `create_story` ONCE with `image_url` = the jpg URL.
- If a permission check blocks the publish, do not retry or work around it; tell Davood in one short message.

Caption format:
```
<one-line hook, phrased as a question to the reader (test from 2 Dec, from the competitor benchmark)>

"<Sahih International text>" (Qur'an S:V)

«<Fooladvand text>» (ترجمه فولادوند)

<one or two short sentences on the meaning>

Save this and share it with someone who needs it today. Follow for a verse a day.
(From 21 Dec: when the hook is about another person, replace the first sentence with a matching one, e.g. "Save this and send it to someone you pray for.")

Recitation: Mishary Rashid Alafasy. English reading: Ibrahim Walk (Sahih International). Audio via Quran Foundation.

#QuranWisdom #SurahAlBaqarah #VersesOfWisdom #IslamicReminder #QuranVerses #<topical> #Islam #Muslim #قرآن #قران #حکمت #خودشناسی #معرفت
```
(Change #SurahAlBaqarah to the current surah.)

## 6. Record
- Move the tracker line to "Published" with the media id; update "Last published".
- Update `/tmp/claude/memory/team/silo/reel-automation-research.md` progress line if memory is available.
- Reply to Davood only if something failed; otherwise stay quiet.
