# Automatic daily Reels — rules

Mayank (the owner) chose fully automatic daily Reels on 7 Dec 2026. From 14 Dec 2026, on any
India date that has no `"type": "video"` entry in `schedule.json`, the daily scheduled task writes,
renders and posts one new Reel using these rules.

## Format
- Write `reels/auto/<YYYY-MM-DD>.json`: a JSON **list with one object**, in the same shape as
  `reels/reels_content.json`. The object has `date_ist`, `file` (`auto_<YYYY-MM-DD>_<slug>`),
  `theme`, `root_hz` (pick one of 164.8, 174.6, 185.0, 196.0, 207.7, 220.0), `scenes`, `alt_text`
  and `caption`.
- `scenes`: one `{"kind": "hook", "kicker": "<Day> · <Theme>", "text": ...}` and then 4 beats
  `{"text": ...}`. Each beat is 25 words or fewer. Exactly one beat has `"accent": true` (the key
  line). A beat with `"small": true` is only for a source credit. In each scene, wrap the 1–3 most important words in `*asterisks*`. They show on a yellow highlight. Example: `"Progress isn't loud.\nIt's just *consistent.*"`. See `reels/auto/2026-12-07.json`.
- Render with the animated Sunrise style (Mayank chose it on 7 Dec 2026): `python3 reels/build_reels_v2.py reels/auto/<date>.json`. This writes the .mp4 and
  `_cover.jpg` into `reels/` (the script's folder). Check the .mp4 exists and lasts 15–30 s
  (use ffprobe).
- Caption: first line is a hook. The second line expands on it, then a question to the audience,
  then a blank line, then `Follow @themindsetlab2027 for one idea a day. Save this for later.`,
  then a blank line and 10 relevant hashtags, including `#reels`.

## Content
- Rotate themes: mindset, motivation, positive thinking, money mindset, out-of-the-box thinking.
  Don't use the same theme as yesterday's Reel.
- Read every `reels/reels_content.json`, every `reels/auto/*.json` and `week*/` content. Don't
  repeat a topic or a key idea that's already been posted.
- Original wording. Only quote or credit a real person, book or study if you are certain of the
  exact words and source. If you're not certain, leave the quote out. Never invent statistics.
- Never cover: medical or mental-health treatment, diets or weight, specific investments, stocks,
  crypto or loans, politics, religion, real private individuals, or anything about self-harm.
  Money content stays general (saving, spending habits, mindset). It must not be financial advice.
- Tone: warm, direct, practical. Each Reel ends with something the viewer can do today.
