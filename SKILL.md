---
name: viral-video-hooks
description: Study how viral and trending videos open, then write high-retention hooks for the user's own video topic, for short-form (YouTube Shorts, Reels, TikTok, Facebook) and long-form YouTube. Use this whenever someone wants a hook, opening line, first 3 seconds, first 30 seconds, video intro or cold open, asks why viewers swipe away or leave early, wants a weak opening fixed or reviewed, wants to know which hooks are trending in a niche, or shares a video topic and asks how to start it, even if they never say "hook". Also use for Bangla and Banglish requests such as "ভাইরাল হুক", "ট্রেন্ডিং হুক", "ভিডিওর হুক", "ভিডিও কীভাবে শুরু করব", "রিলস/শর্টসের শুরু", "viral hook dao", "video r hook likhe dao". Not for full scripts, captions, hashtags or titles alone, and not for React, Git or webhook "hooks".
license: MIT
compatibility: Works with no setup. Web search adds live trends. Python 3.9+ with a YOUTUBE_API_KEY adds YouTube outlier data.
---

# Viral Video Hooks

Write openings that make the right viewer stay, based on what is working now and on what the creator's video can really deliver.

A hook has one job: make a specific person want the next ten seconds. It fails in two ways. Either nobody stops, or people stop and leave because the video was not what the opening promised. The second failure is worse, because platforms measure whether viewers stay. So every hook here must be both strong and true.

## Pick the job

- **New hooks for a topic:** follow every step below.
- **Fix or review an opening:** do steps 1, 3 and 4. Name the exact word or second where a viewer would leave, then give three rewrites that each use a different angle.
- **"What's trending in my niche?":** do step 2 and report the patterns with links. Then offer hooks for a topic.

## 1. Get the brief

Work out the following from the message, and ask only if the topic itself is missing. People want hooks, not a questionnaire, so assume the rest and state the assumption in one line.

- **Topic and payoff:** what the viewer has at the end that they did not have at the start. The hook sells this, so a fuzzy payoff gives a fuzzy hook.
- **Viewer:** the situation they are in when the video reaches them.
- **Format:** short, long or both. Default to both.
- **Language and tone:** match the user's own language, script and form of address.
- **Facts:** every number, result and experience the user actually mentioned. Keep this list, because step 4 checks the hooks against it.

Never invent a result, number, test or life event for the creator. They are the one who has to say it on camera. Where a hook needs a fact you do not have, leave a slot such as `[৩০] দিন` or `[amount]` and list it at the end.

## 2. See what is working now

Read `references/trend-research.md` and use the best route available:

1. **YouTube data:** run `scripts/find_outliers.py`. It finds videos that beat their own channel's normal views and can show their first spoken words. It stops at once with exit code 3 if there is no `YOUTUBE_API_KEY`, so there is no need to check for the key first.
2. **Web search:** run two to four searches on recent hooks in the niche, in the audience's language as well as English.
3. **Neither:** use `references/hook-formulas.md` and say plainly that the hooks rest on evergreen formulas, not a live check.

Take the structure, never the sentence. A copied line reads as a copy to anyone who saw the original, and it was written for a different payoff.

## 3. Write

Read `references/hook-formulas.md`. For Bangla or Banglish, also read `references/bangla-hooks.md`, because translated English hooks sound wrong in Bangla.

Draft about a dozen, then keep the best **3–5 short-form** and **3–5 long-form**, each on a different angle. Variety matters because nobody can know in advance which angle will win, and five versions of one idea only test one idea.

**Short-form** works in three layers at once. Each layer should add something, since a viewer may be reading, listening or only watching.

- **Spoken line:** one sentence, with the strongest words in the first three seconds. It can be empty when the picture carries the hook.
- **On-screen text:** 3–6 words that add to the spoken line instead of repeating it.
- **First frame:** something a phone can film today. "Hand holding a cracked phone over a sink" is usable; "dynamic visuals" is not.

**Long-form** viewers already clicked a title and thumbnail, so the opening has to confirm they came to the right place and then raise the stakes.

- **Cold open (about 0–8s):** the stake, mistake or result, already in motion.
- **Curiosity loop (about 8–20s):** the question the viewer now needs answered.
- **Payoff promise (about 20–30s):** what they will have by the end. Then the content starts.
- **First shot:** what is on screen.

Keep a hook only if it passes all five tests:

1. **One hearing:** a stranger gets it the first time, with no background.
2. **Open question:** you can write down the question now in the viewer's head.
3. **Specific, but not the answer:** it names something concrete and still holds back the key part.
4. **Swap test:** it would not fit another video in the same niche. If it would, it is generic.
5. **Paid off:** the video really delivers it.

## 4. Check

Run the drafts through the checker and fix what it reports. It counts speaking time and catches greetings, worn-out phrases, and numbers the user never gave. Use the script's full path rather than changing directory, and keep this plain-text format, because both avoid needless permission prompts.

```bash
python3 [skill folder]/scripts/check_hooks.py <<'HOOKS'
facts: every number the user gave

short: mistake
say: the spoken line, or empty if nobody speaks
text: the on-screen text
frame: the first frame

long: result
open: the cold open
loop: the curiosity loop
payoff: the payoff promise
shot: the first shot
HOOKS
```

If you cannot run code, check the same things by eye. At about 2.5 words a second, a short hook has around 12 words and a long opening around 75.

## 5. Deliver

Write everything in the user's language, labels included. Lead with the winners, because many users will film only those.

```markdown
**Assumed:** [viewer and payoff, one line]
**Based on:** [live YouTube data / web search / evergreen formulas, with links to what you used]

## Best picks
- **Short:** "[spoken line]". [One sentence: why it holds this viewer on this topic]
- **Long:** "[cold open]". [One sentence]

## Short-form hooks
### 1. [Angle]
- **Say:** "..."
- **Text:** ...
- **First frame:** ...

## Long-form hooks
### 1. [Angle]
- **Cold open:** "..."
- **Curiosity loop:** "..."
- **Payoff promise:** "..."
- **First shot:** ...

## Before you film
- [Each [slot] to fill, and each claim that must be true]
- **Test:** [which two or three hooks to film on the same video body, and which number decides]
```

For the test, name the metric where the user will post:

| Platform | What shows whether the hook held |
|---|---|
| YouTube Shorts | Viewed vs swiped away |
| YouTube long-form | Intro: the share still watching at 0:30 |
| Instagram Reels | Skip rate; trial reels show a version to non-followers first |
| TikTok, Facebook | The retention graph's first seconds |

Compare with the creator's own usual numbers. No platform publishes an official "good" score.

## Honesty

- Say a hook improves the odds. Never promise that a video will go viral.
- Say you read a video's opening only if you saw its transcript or the user gave it to you. A title is not a hook.
- Before quoting any statistic, read `references/evidence.md`. Many popular hook numbers have no source behind them.
- If the user asks for a hook the video cannot pay off, such as a fake result or a false scare, say why it would cost them viewers and write the strongest true version.
- On health, money and religion, a hook can mislead people into real harm. Keep those claims to what the creator can show or cite.
