"""Run with: python -m unittest discover tests"""

import contextlib
import io
import json
import os
import sys
import threading
import types
import unittest
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import check_hooks  # noqa: E402
import find_outliers  # noqa: E402

NOW = datetime.now(timezone.utc)


def video(vid, channel, views, duration="PT45S", age=30, live=False):
    return {
        "id": vid,
        "snippet": {
            "title": f"Title {vid}", "channelTitle": f"Name {channel}", "channelId": channel,
            "publishedAt": (NOW - timedelta(days=age)).strftime("%Y-%m-%dT%H:%M:%SZ"), "liveBroadcastContent": "none"},
        "statistics": {} if views is None else {"viewCount": str(views)},
        "contentDetails": {"duration": duration},
        **({"liveStreamingDetails": {}} if live else {}),
    }


class FakeYouTube(BaseHTTPRequestHandler):
    """Small channel with a real hit, big channel with an ordinary video, and a channel too new to judge."""

    videos = {v["id"]: v for v in [
        video("hit", "small", 200_000), video("usual", "big", 2_000_000), video("newbie", "new", 90_000),
        video("live", "small", 500_000, live=True), video("hidden", "small", None),
        video("longhit", "small", 120_000, "PT12M3S"),
        *[video(f"s{i}", "small", 10_000) for i in range(6)],
        *[video(f"sl{i}", "small", 40_000, "PT10M") for i in range(6)],
        *[video(f"b{i}", "big", 3_000_000) for i in range(6)],
        video("sfresh", "small", 5, age=1),
    ]}
    search = ["hit", "usual", "newbie", "live", "hidden", "longhit"]
    calls = []
    fail = None

    def do_GET(self):
        url = urlparse(self.path)
        resource, query = url.path.strip("/"), {k: v[0] for k, v in parse_qs(url.query).items()}
        self.calls.append((resource, query, self.headers.get("X-goog-api-key")))
        if self.fail:
            code, body = self.fail
            return self.reply(code, body)
        if resource == "search":
            short = query["videoDuration"] == "short"
            ids = [i for i in self.search if (i != "longhit") == short]
            return self.reply(200, {"items": [{"id": {"videoId": i}} for i in ids]})
        if resource == "videos":
            return self.reply(200, {"items": [self.videos[i] for i in query["id"].split(",")]})
        if resource == "channels":
            return self.reply(200, {"items": [
                {"id": c, "contentDetails": {"relatedPlaylists": {"uploads": "UU" + c}},
                 "statistics": {"subscriberCount": "1234", "hiddenSubscriberCount": False}}
                for c in query["id"].split(",")]})
        owner = query["playlistId"][2:]
        ids = [i for i, v in self.videos.items() if v["snippet"]["channelId"] == owner]
        return self.reply(200, {"items": [{"contentDetails": {"videoId": i}} for i in ids]})

    def reply(self, code, body):
        self.send_response(code)
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())

    def log_message(self, *args):
        pass


class OutlierTest(unittest.TestCase):
    def setUp(self):
        FakeYouTube.calls, FakeYouTube.fail = [], None
        self.server = HTTPServer(("127.0.0.1", 0), FakeYouTube)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        patches = [
            mock.patch.object(find_outliers, "API_BASE", f"http://127.0.0.1:{self.server.server_port}/"),
            mock.patch.dict(os.environ, {"YOUTUBE_API_KEY": "secret-key", "no_proxy": "127.0.0.1"}),
        ]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def run_main(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = find_outliers.main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def test_ranks_by_channel_norm_not_raw_views(self):
        code, out, _ = self.run_main("food", "--json")
        report = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual([v["id"] for v in report["results"]["short"]], ["hit"])
        self.assertEqual(report["results"]["short"][0]["score"], 20.0)
        self.assertEqual(report["no_baseline"], 1)

    def test_tiny_channels_do_not_get_huge_scores(self):
        tiny = {v["id"]: v for v in [video("lucky", "tiny", 50_000), *[video(f"t{i}", "tiny", 100) for i in range(6)]]}
        with mock.patch.object(FakeYouTube, "videos", tiny), mock.patch.object(FakeYouTube, "search", ["lucky"]):
            _, out, _ = self.run_main("food", "--format", "short", "--json")
        found = json.loads(out)["results"]["short"][0]
        self.assertEqual((found["channel_median"], found["score"]), (100, 50.0))

    def test_long_videos_use_a_long_baseline(self):
        _, out, _ = self.run_main("food", "--format", "long", "--json")
        found = json.loads(out)["results"]["long"]
        self.assertEqual([(v["id"], v["channel_median"], v["score"]) for v in found], [("longhit", 40_000, 3.0)])

    def test_bangla_query_and_filters_reach_the_api(self):
        self.run_main("ঢাকার খাবার", "--format", "short", "--region", "BD", "--lang", "bn")
        resource, query, key = FakeYouTube.calls[0]
        self.assertEqual((resource, query["q"], query["regionCode"], query["relevanceLanguage"], query["videoDuration"]),
                         ("search", "ঢাকার খাবার", "BD", "bn", "short"))
        self.assertEqual(key, "secret-key")
        self.assertTrue(all("key" not in q for _, q, _ in FakeYouTube.calls))

    def test_api_error_is_readable_and_hides_the_key(self):
        FakeYouTube.fail = (403, {"error": {"message": "Quota <b>exceeded</b>", "errors": [{"reason": "quotaExceeded"}]}})
        code, _, err = self.run_main("food")
        self.assertEqual(code, find_outliers.EXIT_API_ERROR)
        self.assertIn("quotaExceeded", err)
        self.assertNotIn("secret-key", err)

    def test_missing_key(self):
        with mock.patch.dict(os.environ, {"YOUTUBE_API_KEY": ""}):
            code, _, err = self.run_main("food")
        self.assertEqual(code, find_outliers.EXIT_NO_KEY)
        self.assertIn("trend-research.md", err)

    def fake_captions(self, lister):
        module = types.ModuleType("youtube_transcript_api")
        module.YouTubeTranscriptApi = lambda: types.SimpleNamespace(list=lister)
        return mock.patch.dict(sys.modules, {"youtube_transcript_api": module})

    def test_openings_keep_only_the_first_seconds_and_prefer_the_language(self):
        def track(code, *parts):
            snippets = [types.SimpleNamespace(text=t, start=s) for t, s in parts]
            return types.SimpleNamespace(language_code=code, is_generated=True, fetch=lambda: snippets)
        tracks = [track("en", ("English", 0)), track("bn", ("এই দোকানে", 0), ("লাইন কেন?", 2.5), ("পরে", 9))]
        with self.fake_captions(lambda vid: tracks):
            _, out, _ = self.run_main("food", "--format", "short", "--lang", "bn", "--openings")
        self.assertIn('First 5s: "এই দোকানে লাইন কেন?"', out)

    def test_ranking_survives_blocked_captions(self):
        class IpBlocked(Exception):
            pass

        def blocked(vid):
            raise IpBlocked
        with self.fake_captions(blocked):
            code, out, _ = self.run_main("food", "--openings")
        self.assertEqual(code, 0)
        self.assertIn("20.0x", out)
        self.assertIn("blocking caption requests", out)

    def test_caption_failures_name_their_cause(self):
        class TranscriptsDisabled(Exception):
            pass

        def disabled(vid):
            raise TranscriptsDisabled
        with self.fake_captions(disabled):
            _, out, _ = self.run_main("food", "--openings")
        self.assertIn("for 2 video(s): TranscriptsDisabled x2.", out)

    def test_durations(self):
        self.assertEqual([find_outliers.parse_duration(d) for d in ("PT45S", "PT3M", "PT1H2M3S", "P1DT1S", "P0D", None)],
                         [45, 180, 3723, 86401, 0, 0])


class CheckHooksTest(unittest.TestCase):
    def short(self, say, text="তিন নম্বরটা দেখুন"):
        return f"short: mistake\nsay: {say}\ntext: {text}\nframe: হাতে ভাঙা ফোন\n"

    def check(self, *hooks, facts=""):
        return check_hooks.check(*check_hooks.parse(f"facts: {facts}\n" + "\n".join(hooks)), 2.5)

    def test_clean_bangla_hook_passes(self):
        self.assertEqual(self.check(self.short("ভাত এভাবে রাঁধলে পুষ্টির অর্ধেকই ফেলে দিচ্ছেন।")), ([], []))

    def test_bangla_words_are_not_split_at_vowel_signs(self):
        self.assertEqual(len(check_hooks.words("দোকানে এত লাইন কেন — জানেন?")), 5)

    def test_greetings_fail_in_three_scripts(self):
        for line in ("Hey guys, look at this", "Welcome back to the channel", "হ্যালো বন্ধুরা, কেমন আছেন", "আজকের ভিডিওতে দেখাবো",
                     "Hello bondhura, ajke dekhabo", "In this video I show you"):
            fails, _ = self.check(self.short(line))
            self.assertTrue(any("greeting" in f for f in fails), line)

    def test_ordinary_lines_are_not_called_greetings(self):
        for line in ("Hidden fees ate my salary", "His phone died in a week", "হাইওয়েতে এই ভুলটা করবেন না", "Today's rice is a lie"):
            fails, _ = self.check(self.short(line))
            self.assertFalse(any("greeting" in f for f in fails), line)

    def test_salam_is_a_suggestion_not_a_failure(self):
        fails, warns = self.check(self.short("আসসালামু আলাইকুম, এই ভুলটা করবেন না"))
        self.assertEqual(fails, [])
        self.assertTrue(any("salam" in w for w in warns))

    def test_invented_numbers_fail_and_supplied_or_bracketed_ones_pass(self):
        fails, _ = self.check(self.short("৩০ দিনে ১২,০০০ টাকা বাঁচল"), facts="12000 taka")
        self.assertEqual(len([f for f in fails if "not in facts" in f]), 1)
        self.assertIn("30", fails[0])
        self.assertEqual(self.check(self.short("[৩০] দিনে ১২,০০০ টাকা বাঁচল"), facts="12000 taka")[0], [])

    def test_length_and_text_limits(self):
        fails, _ = self.check(self.short("word " * 18, text="one two three four five six seven"))
        self.assertEqual(len(fails), 2)
        fails, _ = self.check(f"long: a\nopen: {'w ' * 20}\nloop: {'w ' * 30}\npayoff: {'w ' * 30}\nshot: v")
        self.assertTrue(any("32.0s" in f for f in fails))

    def test_silent_hook_is_allowed_but_missing_fields_are_not(self):
        self.assertEqual(self.check(self.short(""))[0], [])
        fails, _ = self.check("short: mistake\nsay: ঠিক আছে\ntext: দেখুন")
        self.assertEqual(fails, ["short 1: 'frame' is missing"])

    def test_repeats_and_worn_out_phrases(self):
        fails, warns = self.check(self.short("You won’t believe this"), self.short("You won’t believe that"))
        self.assertEqual(len(fails), 2)
        self.assertEqual(len(warns), 2)

    def test_wrapped_lines_and_colons_stay_in_their_field(self):
        facts, hooks = check_hooks.parse(
            "facts: 5 kg\n3 days\n\nshort: pov\nsay: POV: you said\n  on my way\ntext: 6:30 already\nframe: shower\n")
        self.assertEqual(facts, "5 kg 3 days")
        self.assertEqual(hooks, [{"kind": "short", "angle": "pov", "say": "POV: you said on my way",
                                  "text": "6:30 already", "frame": "shower"}])

    def test_bad_input_exits_2(self):
        for raw in (b"", b"facts: 3", b"just a line", b"\xff\xfe"):
            stdin = types.SimpleNamespace(buffer=io.BytesIO(raw))
            with mock.patch.object(sys, "stdin", stdin), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(check_hooks.main([]), 2, raw)


if __name__ == "__main__":
    unittest.main()
