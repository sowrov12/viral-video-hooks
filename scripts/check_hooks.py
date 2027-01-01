#!/usr/bin/env python3
"""Check drafted hooks for the mistakes that are easy to miss by eye.

Catches lines too long to say in time, slow greetings, worn-out phrases, crowded
on-screen text, repeated angles, and numbers the creator never supplied.
It cannot judge whether a hook is good; it only removes reasons for it to fail.

Reads plain text from a file or stdin:

  facts: 30 days, ১২,০০০ টাকা

  short: mistake
  say: the spoken line (leave empty if nobody speaks)
  text: the on-screen text
  frame: the first frame

  long: result
  open: the cold open
  loop: the curiosity loop
  payoff: the payoff promise
  shot: the first shot

The word after "short:" or "long:" is the angle. "facts" holds every number the
creator gave. Put unknown values in [brackets].

Exit code: 0 clean or warnings only, 1 something must be fixed, 2 unreadable input.
"""

import argparse
import re
import sys

# A rule of thumb for clear, energetic speech. Real pace varies: read the line aloud to be sure.
WORDS_PER_SECOND = 2.5
SHORT_WARN_SECONDS, SHORT_FAIL_SECONDS = 5, 7
LONG_FAIL_SECONDS = 30
COLD_OPEN_WARN_SECONDS = 10
TEXT_MAX_WORDS = 6

FIELDS = {"short": ["say", "text", "frame"], "long": ["open", "loop", "payoff", "shot"]}
MAY_BE_EMPTY = {"say"}

SLOW_OPENERS = [
    r"(hey|hi|hello|what'?s up)\b", r"welcome( back)?\b", r"my name is\b", r"in (this|today'?s) video\b",
    r"(so )?today (i|we)('?m| am|'?re| are|'?ll| will)\b", r"before we (start|begin|get)\b",
    r"(হ্যালো|হেলো|হাই|হেই)(?=\s|,|!|$)", r"স্বাগত", r"বন্ধুরা", r"(আজকের|এই) (ভিডিওতে|ভিডিওটিতে|ভিডিওটা)",
    r"আজ(কে)? (আমি|আমরা|আপনাদের)", r"আমার নাম", r"শুরু করার আগে", r"(hello|hi|hey) (bondhura|bhai|guys)",
]
SALAM = r"(আসসালামু|আস-সালামু|assalamu|as-salamu)"
WORN_OUT = [
    "game changer", "game-changer", "you won't believe", "blow your mind", "let's dive in", "buckle up",
    "here's the thing", "watch till the end", "watch until the end", "like and subscribe", "secret sauce",
    "গেম চেঞ্জার", "বিশ্বাস করবেন না", "বিশ্বাসই করবেন না", "অবাক হয়ে যাবেন", "চোখ কপালে", "শেষ পর্যন্ত দেখুন",
    "শেষ পর্যন্ত দেখবেন", "চলুন শুরু করা যাক", "চলুন জেনে নেওয়া যাক", "লাইক কমেন্ট", "সাবস্ক্রাইব কর",
]

BENGALI_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")


def words(text):
    # Split on spaces: \w does not match Bangla vowel signs, so a regex would cut words apart.
    return [w for w in text.split() if any(ch.isalnum() for ch in w)]


def seconds(text, pace):
    return len(words(text)) / pace


def numbers(text):
    text = re.sub(r"\[[^\]]*\]", " ", text).translate(BENGALI_DIGITS)
    found = re.findall(r"\d+(?:[.,]\d+)*", text)
    return {re.sub(r"\.0+$", "", n.replace(",", "")) for n in found}


def normal(text):
    return " ".join(words(re.sub(r"[।,.!?…\"'“”‘’\-–—:;]", " ", text.lower())))


def parse(source):
    """Turn the plain-text format into (facts, hooks). Unlabelled lines continue the field above."""
    facts, hooks, target, field = [], [], None, None
    for line in source.lstrip("\ufeff").splitlines():
        label, colon, rest = line.partition(":")
        label, rest = label.strip().lower(), rest.strip()
        if colon and label == "facts":
            facts.append(rest)
            target, field = None, None
        elif colon and label in FIELDS:
            target, field = {"kind": label, "angle": rest}, "angle"
            hooks.append(target)
        elif colon and target and label in FIELDS[target["kind"]]:
            target[label], field = rest, label
        elif line.strip() and target:
            target[field] = f"{target[field]} {line.strip()}".strip()
        elif line.strip() and facts:
            facts.append(line.strip())
        elif line.strip():
            raise ValueError(f"unexpected line before the first hook: {line.strip()!r}")
    if not hooks:
        raise ValueError("no hooks found; start each one with 'short: angle' or 'long: angle'")
    return " ".join(facts), hooks


def check(facts, hooks, pace):
    fails, warns = [], []
    known = numbers(facts)
    for kind, fields in FIELDS.items():
        angles, starts = {}, {}
        for index, hook in enumerate([h for h in hooks if h["kind"] == kind], 1):
            name = f"{kind} {index}"
            for field in ["angle", *fields]:
                if field not in hook or (not hook[field] and field not in MAY_BE_EMPTY):
                    fails.append(f"{name}: '{field}' is missing")
            opening = hook.get("say" if kind == "short" else "open", "")
            said = opening if kind == "short" else " ".join([opening, hook.get("loop", ""), hook.get("payoff", "")])
            shown = hook.get("text", "")

            length = seconds(said, pace)
            if kind == "short":
                if length > SHORT_FAIL_SECONDS:
                    fails.append(f"{name}: about {length:.1f}s to say; cut to {SHORT_WARN_SECONDS}s or less")
                elif length > SHORT_WARN_SECONDS:
                    warns.append(f"{name}: about {length:.1f}s to say; make sure the first 3s already hook")
                if len(words(shown)) > TEXT_MAX_WORDS:
                    fails.append(f"{name}: on-screen text has {len(words(shown))} words; keep it to {TEXT_MAX_WORDS}")
                if shown and normal(shown) == normal(opening):
                    warns.append(f"{name}: on-screen text repeats the spoken line; let it add something")
            else:
                if length > LONG_FAIL_SECONDS:
                    fails.append(f"{name}: about {length:.1f}s in total; the promise must land within {LONG_FAIL_SECONDS}s")
                if seconds(opening, pace) > COLD_OPEN_WARN_SECONDS:
                    warns.append(f"{name}: cold open runs about {seconds(opening, pace):.1f}s before the loop starts")

            if re.match(SALAM, opening, re.IGNORECASE):
                warns.append(f"{name}: salam comes first; say the hook, then give salam")
            elif any(re.match(r"\W*" + pattern, opening, re.IGNORECASE) for pattern in SLOW_OPENERS):
                fails.append(f"{name}: opens with a greeting or setup; start on the hook itself")

            everything = f"{said} {shown}"
            for phrase in WORN_OUT:
                if phrase in everything.lower().replace("’", "'"):
                    fails.append(f"{name}: worn-out phrase \"{phrase}\"")
            for number in sorted(numbers(everything) - known):
                fails.append(f"{name}: {number} is not in facts; confirm it, or write it as a [placeholder]")

            angle = hook["angle"].lower()
            if angle and angle in angles:
                warns.append(f"{name}: same angle as {kind} {angles[angle]} ({angle})")
            angles.setdefault(angle, index)
            start = " ".join(normal(opening).split()[:2])
            if start and start in starts:
                warns.append(f"{name}: starts with the same words as {kind} {starts[start]} (\"{start}\")")
            starts.setdefault(start, index)
    return fails, warns


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file", nargs="?", default="-", help="text file, or - for stdin (default)")
    parser.add_argument("--pace", type=float, default=WORDS_PER_SECOND, help="words per second (default 2.5)")
    args = parser.parse_args(argv)
    try:
        if args.file == "-":
            source = sys.stdin.buffer.read().decode("utf-8")
        else:
            with open(args.file, encoding="utf-8") as handle:
                source = handle.read()
        facts, hooks = parse(source)
    except (OSError, ValueError) as error:
        print(f"Could not read hooks: {error}", file=sys.stderr)
        return 2
    fails, warns = check(facts, hooks, args.pace)
    for line in fails:
        print(f"FIX   {line}")
    for line in warns:
        print(f"CHECK {line}")
    print(f"{len(hooks)} hooks checked: {len(fails)} to fix, {len(warns)} to look at")
    return 1 if fails else 0


if __name__ == "__main__":
    # Windows consoles often default to an encoding that cannot print Bangla.
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
