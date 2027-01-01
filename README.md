# Viral Video Hooks

ভিডিওর টপিক দিন, পাবেন শর্ট আর লং ভিডিওর জন্য শক্তিশালী হুক। এটা Claude-এর একটা স্কিল: আপনার niche-এ এখন কোন ধরনের শুরু কাজ করছে সেটা দেখে, তারপর আপনার টপিক অনুযায়ী হুক লেখে।

*A Claude skill that studies how viral videos open, then writes short-form and long-form hooks for your topic in Bangla, Banglish, English or any other language. [English summary](#english)*

## কী পাবেন

- **শর্ট ভিডিও (Shorts, Reels, TikTok):** ৩–৫টা হুক। প্রতিটায় কী বলবেন, স্ক্রিনে কী লেখা থাকবে, প্রথম ফ্রেমে কী দেখাবেন।
- **লং ভিডিও (YouTube):** ৩–৫টা হুক। প্রতিটায় শুরুর লাইন, কৌতূহল, প্রতিশ্রুতি আর প্রথম শট।
- **সেরা পছন্দ:** দুই ধরনের একটা করে সেরা হুক, কারণসহ।
- **শুটের আগের তালিকা:** কোন সংখ্যা নিজেরটা বসাবেন, কোন দুই-তিনটা হুক টেস্ট করবেন, আর কোন মেট্রিক দেখে বুঝবেন কোনটা জিতল।

পুরোনো হুক দিলে কোথায় দর্শক চলে যাচ্ছে সেটা ধরিয়ে দিয়ে নতুন করে লিখে দেয়।

## সাধারণ হুক-তালিকা থেকে আলাদা কোথায়

- **আসল ডেটা:** যেসব ভিডিও নিজের চ্যানেলের স্বাভাবিক ভিউয়ের চেয়ে কয়েক গুণ ভালো করেছে, সেগুলো খুঁজে বের করে। বড় চ্যানেলের সাধারণ ভিডিওকে ভাইরাল ভেবে ভুল করে না।
- **বানানো দাবি নেই:** আপনি যে সংখ্যা বা অভিজ্ঞতার কথা বলেননি, সেটা হুকে ঢোকায় না। ফাঁকা ঘর রাখে, আপনি আসলটা বসান।
- **আসল বাংলা:** ইংরেজি হুকের অনুবাদ নয়, মানুষ যেভাবে কথা বলে সেভাবে লেখা।
- **নিজে যাচাই করে:** লাইনটা কয় সেকেন্ড লাগবে, "হ্যালো বন্ধুরা" দিয়ে শুরু হলো কি না, স্ক্রিনের লেখা বেশি লম্বা কি না, একটা স্ক্রিপ্ট দিয়ে মিলিয়ে নেয়।

## ইনস্টল

**Claude Code**

```bash
git clone https://github.com/sowrov12/viral-video-hooks ~/.claude/skills/viral-video-hooks
```

**Claude অ্যাপ বা claude.ai:** এই রেপোর ZIP ডাউনলোড করে স্কিল সেটিংসে আপলোড করুন। GitHub ফোল্ডারের নামের শেষে `-main` যোগ করে, তাই আগে নামটা `viral-video-hooks` করে আবার ZIP করে নিন।

## ব্যবহার

স্বাভাবিকভাবে বললেই হবে:

> আমি বাসায় বসে ৫০০০ টাকায় আচারের ব্যবসা নিয়ে ভিডিও বানাবো। শর্ট আর লং দুইটার হুক দাও।

> amar reels er jonno hook dao, topic: rater bhat bad diye 1 mashe 3 kg komano

> People leave my YouTube video in the first 20 seconds. Here is my opening: ...

ভালো ফল পেতে আপনার আসল সংখ্যা, ফলাফল বা ঘটনা লিখে দিন। হুকের জোর সেখান থেকেই আসে।

## YouTube-এর লাইভ ডেটা (ঐচ্ছিক)

এটা ছাড়াও স্কিল কাজ করে, তখন ওয়েব সার্চ বা পরীক্ষিত কাঠামো ব্যবহার করে। লাইভ ডেটা চাইলে:

1. [Google Cloud Console](https://console.cloud.google.com/)-এ একটা প্রজেক্ট খুলে **YouTube Data API v3** চালু করুন।
2. একটা API key বানিয়ে `YOUTUBE_API_KEY` নামে environment variable হিসেবে রাখুন। key কখনো রেপোতে রাখবেন না।
   Claude Code-এর ক্লাউড সেশনে key রাখুন **Network secrets**-এ (host `youtube.googleapis.com`, header `X-goog-api-key`), আর `YOUTUBE_API_KEY`-তে দিন যেকোনো লেখা, যেমন `placeholder`। আসল key-টা অনুরোধের সময় নিজে থেকে বসে যায়।
3. ভাইরাল ভিডিওর প্রথম কথাগুলোও পড়তে চাইলে:

```bash
pip install youtube-transcript-api
```

নিজে চালিয়ে দেখতে:

```bash
python3 scripts/find_outliers.py "street food dhaka" "ঢাকার স্ট্রিট ফুড" --region BD --lang bn --openings
```

`youtube-transcript-api` YouTube-এর অফিসিয়াল টুল নয়। YouTube বেশিরভাগ ক্লাউড সার্ভার থেকে এটা আটকে দেয়, তাই ভিডিওর প্রথম কথাগুলো সাধারণত শুধু নিজের কম্পিউটারে Claude Code চালালে পড়া যায়। claude.ai বা ক্লাউড সেশনে এটা ছাড়াই ভিডিওর তালিকা পাবেন।

## সীমাবদ্ধতা

- ভালো হুক সম্ভাবনা বাড়ায়, ভাইরাল হওয়ার নিশ্চয়তা দেয় না।
- লাইভ ডেটা শুধু YouTube-এর। TikTok, Instagram আর Facebook-এর জন্য ওয়েব সার্চ ব্যবহার হয়।
- কোনো ভিডিও ভালো করলেই প্রমাণ হয় না যে হুকই কারণ। টপিক, টাইটেল বা থাম্বনেইলও হতে পারে।

## ফাইল

```
viral-video-hooks/
├── SKILL.md                     মূল নির্দেশনা
├── references/
│   ├── hook-formulas.md         ১৩টা শর্ট ও ৮টা লং হুকের কাঠামো
│   ├── bangla-hooks.md          বাংলায় স্বাভাবিক হুক লেখার নিয়ম ও উদাহরণ
│   ├── trend-research.md        ভাইরাল হুক খোঁজা ও বিশ্লেষণের পদ্ধতি
│   └── evidence.md              গবেষণা, সূত্র আর যেসব সংখ্যা বিশ্বাস করবেন না
├── scripts/
│   ├── find_outliers.py         চ্যানেলের স্বাভাবিকের চেয়ে ভালো করা ভিডিও খোঁজে
│   └── check_hooks.py           হুকের দৈর্ঘ্য, শুরু আর সংখ্যা যাচাই করে
├── evals/                       স্কিলের পরীক্ষার কেস
└── tests/                       স্ক্রিপ্টের টেস্ট
```

টেস্ট চালাতে:

```bash
python3 -m unittest discover tests
```

## English

Give it a video topic and it returns 3–5 short-form hooks (spoken line, on-screen text, first frame) and 3–5 long-form openings (cold open, curiosity loop, payoff promise, first shot), with the best of each and a plan for testing them. It can also diagnose and rewrite an opening you already have.

- **Real data:** with a YouTube Data API key, it ranks recent videos in your niche against their own channel's median views and can read their opening words. Without a key it uses web search, or evergreen structures, and tells you which.
- **No invented claims:** numbers you did not supply become slots for you to fill.
- **Sourced advice:** `references/evidence.md` separates platform guidance and published studies from recycled marketing statistics.

Install for Claude Code with the `git clone` command above, or upload the repository as a ZIP in the Claude app's skill settings, with the folder renamed from `viral-video-hooks-main` to `viral-video-hooks`.

## License

[MIT](LICENSE)
