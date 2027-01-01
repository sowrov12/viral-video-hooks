#!/usr/bin/env python3
"""Find YouTube videos that beat their own channel's normal views, and show how they open.

Raw view counts mostly measure channel size. This divides each video's views by the
median of that channel's recent uploads in the same format, so a 200K video on a
channel that usually gets 10K (20x) ranks above a 2M video on a channel that
usually gets 3M (0.7x).

Needs a YouTube Data API key in the YOUTUBE_API_KEY environment variable.
Standard library only. `--openings` also needs: pip install youtube-transcript-api

Example:
  python find_outliers.py "street food dhaka" "ঢাকার স্ট্রিট ফুড" \
      --format both --region BD --lang bn --days 90 --openings
"""

import argparse
import json
import os
import re
import statistics
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

API_BASE = "https://youtube.googleapis.com/youtube/v3/"
# The API has no "is this a Short" field. Shorts can run up to 3 minutes, so length is a proxy.
SHORT_MAX_SECONDS = 180
OPENING_SECONDS = {"short": 5, "long": 30}
# search.list only filters by these buckets: short is under 4 min, medium 4-20, long over 20.
SEARCH_DURATIONS = {"short": ["short"], "long": ["medium", "long"]}
MIN_BASELINE_VIDEOS = 5
# Uploads younger than this are still collecting views and would drag the median down.
BASELINE_MIN_AGE_DAYS = 7
# On a channel that usually gets 100 views, any lucky push looks like a 500x hit.
# Scores treat a smaller median as this many views so such channels do not fill the list.
MEDIAN_FLOOR = 1000
MAX_PER_CHANNEL = 2
PARALLEL_CALLS = 8

EXIT_API_ERROR = 2
EXIT_NO_KEY = 3


class ApiError(Exception):
    pass


def call_api(resource, params, key):
    url = API_BASE + resource + "?" + urllib.parse.urlencode(params)
    # The key goes in a header so it never ends up in a URL, a log or a traceback.
    request = urllib.request.Request(url, headers={"X-goog-api-key": key})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        try:
            detail = json.load(error)["error"]
            reason = detail.get("errors", [{}])[0].get("reason", "")
            message = re.sub(r"<[^>]+>", "", detail.get("message", ""))
        except (ValueError, KeyError, IndexError):
            reason, message = "", error.reason
        raise ApiError(f"YouTube API {resource} failed ({error.code} {reason}): {message}") from None
    except urllib.error.URLError as error:
        raise ApiError(f"Could not reach the YouTube API: {error.reason}") from None


def parse_duration(iso):
    match = re.fullmatch(r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?", iso or "")
    if not match:
        return 0
    days, hours, minutes, seconds = (int(part or 0) for part in match.groups())
    return days * 86400 + hours * 3600 + minutes * 60 + seconds


def parse_time(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def chunks(items, size=50):
    for start in range(0, len(items), size):
        yield items[start:start + size]


def search_ids(query, fmt, args, now, key):
    ids = []
    for duration in SEARCH_DURATIONS[fmt]:
        params = {
            "part": "snippet",
            "type": "video",
            "q": query,
            "order": args.order,
            "videoDuration": duration,
            "publishedAfter": (now - timedelta(days=args.days)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "maxResults": 50,
        }
        if args.region:
            params["regionCode"] = args.region
        if args.lang:
            params["relevanceLanguage"] = args.lang
        data = call_api("search", params, key)
        ids += [item["id"]["videoId"] for item in data.get("items", []) if item.get("id", {}).get("videoId")]
    return ids


def fetch_videos(ids, key):
    videos = {}
    for batch in chunks(list(dict.fromkeys(ids))):
        data = call_api("videos", {"part": "snippet,statistics,contentDetails,liveStreamingDetails", "id": ",".join(batch)}, key)
        for item in data.get("items", []):
            snippet, views = item["snippet"], item.get("statistics", {}).get("viewCount")
            seconds = parse_duration(item.get("contentDetails", {}).get("duration"))
            # Hidden view counts cannot be compared. Streams, including finished ones, have no written
            # opening; the API does not separate them from premieres, so those are dropped too.
            if views is None or seconds == 0 or "liveStreamingDetails" in item:
                continue
            videos[item["id"]] = {
                "id": item["id"],
                "title": snippet["title"],
                "channel": snippet["channelTitle"],
                "channel_id": snippet["channelId"],
                "published": snippet["publishedAt"],
                "views": int(views),
                "seconds": seconds,
                "format": "short" if seconds <= SHORT_MAX_SECONDS else "long",
            }
    return videos


def fetch_channels(channel_ids, key):
    channels = {}
    for batch in chunks(channel_ids):
        data = call_api("channels", {"part": "contentDetails,statistics", "id": ",".join(batch), "maxResults": 50}, key)
        for item in data.get("items", []):
            stats = item.get("statistics", {})
            channels[item["id"]] = {
                "uploads": item["contentDetails"]["relatedPlaylists"].get("uploads"),
                "subscribers": None if stats.get("hiddenSubscriberCount") else int(stats.get("subscriberCount", 0)),
            }
    return channels


def fetch_recent_uploads(playlist_id, key):
    try:
        data = call_api("playlistItems", {"part": "contentDetails", "playlistId": playlist_id, "maxResults": 50}, key)
    except ApiError as error:
        if "playlistNotFound" in str(error):
            return {}
        raise
    return fetch_videos([item["contentDetails"]["videoId"] for item in data.get("items", [])], key)


def baseline(video, uploads, now):
    """Median views of the channel's other recent uploads in the same format, or None."""
    cutoff = now - timedelta(days=BASELINE_MIN_AGE_DAYS)
    views = [
        other["views"] for other in uploads.values()
        if other["id"] != video["id"] and other["format"] == video["format"] and parse_time(other["published"]) < cutoff
    ]
    if len(views) < MIN_BASELINE_VIDEOS:
        return None
    return statistics.median(views)


def find_outliers(args, key, now):
    formats = ["short", "long"] if args.format == "both" else [args.format]
    searches = [(query, fmt) for query in args.queries for fmt in formats]
    with ThreadPoolExecutor(PARALLEL_CALLS) as pool:
        ids = [vid for found in pool.map(lambda s: search_ids(*s, args, now, key), searches) for vid in found]
    found = [v for v in fetch_videos(ids, key).values() if v["format"] in formats and v["views"] >= args.min_views]
    found.sort(key=lambda v: v["views"], reverse=True)

    channel_ids = list(dict.fromkeys(v["channel_id"] for v in found))[:args.max_channels]
    channels = fetch_channels(channel_ids, key)
    playlists = {cid: info["uploads"] for cid, info in channels.items() if info["uploads"]}
    with ThreadPoolExecutor(PARALLEL_CALLS) as pool:
        uploads = dict(zip(playlists, pool.map(lambda playlist: fetch_recent_uploads(playlist, key), playlists.values())))

    scored, no_baseline = [], 0
    for video in found:
        if video["channel_id"] not in uploads:
            continue
        median = baseline(video, uploads[video["channel_id"]], now)
        if median is None:
            no_baseline += 1
            continue
        age_days = max((now - parse_time(video["published"])).days, 1)
        scored.append({
            **video,
            "url": f"https://www.youtube.com/watch?v={video['id']}",
            "subscribers": channels[video["channel_id"]]["subscribers"],
            "channel_median": int(median),
            "score": round(video["views"] / max(median, MEDIAN_FLOOR), 1),
            "views_per_day": video["views"] // age_days,
        })

    results = {}
    for fmt in formats:
        ranked = sorted((v for v in scored if v["format"] == fmt), key=lambda v: v["score"], reverse=True)
        per_channel, picked = {}, []
        for video in ranked:
            if video["score"] < args.min_score or len(picked) == args.top:
                break
            per_channel[video["channel_id"]] = per_channel.get(video["channel_id"], 0) + 1
            # One channel's hot streak should not crowd out everyone else's patterns.
            if per_channel[video["channel_id"]] <= MAX_PER_CHANNEL:
                picked.append(video)
        results[fmt] = picked
    return {"results": results, "checked": len(found), "no_baseline": no_baseline}


def add_openings(results, lang):
    """Attach the words spoken in the opening seconds. Returns a note when captions are unavailable."""
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
    except ImportError:
        return "Openings skipped: run `pip install youtube-transcript-api` first."
    api = YouTubeTranscriptApi()
    languages = list(dict.fromkeys([lang or "en", "en", "bn", "hi"]))
    failures = Counter()
    for fmt, videos in results.items():
        for video in videos:
            try:
                available = list(api.list(video["id"]))
                best = min(available, key=lambda t: (
                    languages.index(t.language_code) if t.language_code in languages else len(languages), t.is_generated))
                snippets = best.fetch()
            except Exception as error:  # the library raises many types; none should lose the ranking
                if type(error).__name__ in ("IpBlocked", "RequestBlocked"):
                    return ("Openings stopped: YouTube is blocking caption requests from this network. "
                            "That is usual on cloud servers; run this on your own computer to read openings.")
                failures[type(error).__name__] += 1
                continue
            words = " ".join(s.text.replace("\n", " ") for s in snippets if s.start < OPENING_SECONDS[fmt])
            video["opening"] = words.strip()
    if not failures:
        return None
    # Name the cause: "no captions" and "the network refused" call for different next steps.
    causes = ", ".join(f"{name} x{count}" for name, count in failures.most_common())
    return f"Openings could not be read for {sum(failures.values())} video(s): {causes}."


def one_line(text):
    return re.sub(r"\s+", " ", text).replace("|", "/").strip()


def to_markdown(report):
    lines = []
    for fmt, videos in report["results"].items():
        lines.append(f"## {'Short-form' if fmt == 'short' else 'Long-form'} outliers")
        if not videos:
            lines.append("None found. Try broader queries, more --days, or a lower --min-score.")
        for rank, video in enumerate(videos, 1):
            subs = "hidden" if video["subscribers"] is None else f"{video['subscribers']:,}"
            lines.append(
                f"{rank}. **{video['score']}x** | {one_line(video['title'])}\n"
                f"   {video['views']:,} views vs channel median {video['channel_median']:,} | {video['seconds']}s | "
                f"{video['published'][:10]} | {one_line(video['channel'])} ({subs} subs)\n"
                f"   {video['url']}")
            if "opening" in video:
                lines.append(f"   First {OPENING_SECONDS[fmt]}s: \"{one_line(video['opening']) or '(no speech)'}\"")
        lines.append("")
    lines.append(f"Checked {report['checked']} videos; {report['no_baseline']} skipped because the channel has "
                 f"fewer than {MIN_BASELINE_VIDEOS} comparable uploads.")
    lines.append(f"Scores treat a channel median under {MEDIAN_FLOOR:,} views as {MEDIAN_FLOOR:,}.")
    lines.append("A high score says the video beat its channel's norm, not that the hook was the reason.")
    if report.get("note"):
        lines.append(report["note"])
    return "\n".join(lines)


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("queries", nargs="+", help="search phrases, as viewers would type them")
    parser.add_argument("--format", choices=["short", "long", "both"], default="both")
    parser.add_argument("--region", help="two-letter country code, e.g. BD, IN, US")
    parser.add_argument("--lang", help="two-letter language code, e.g. bn, en, hi")
    parser.add_argument("--days", type=int, default=90, help="only videos from the last N days (default 90)")
    parser.add_argument("--order", choices=["viewCount", "relevance", "date"], default="viewCount")
    parser.add_argument("--min-views", type=int, default=10000)
    parser.add_argument("--min-score", type=float, default=2.0, help="times the channel median (default 2)")
    parser.add_argument("--max-channels", type=int, default=40)
    parser.add_argument("--top", type=int, default=10, help="results per format (default 10)")
    parser.add_argument("--openings", action="store_true", help="also read the first spoken words from captions")
    parser.add_argument("--json", action="store_true", help="print JSON instead of Markdown")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    key = os.environ.get("YOUTUBE_API_KEY", "").strip()
    if not key:
        print("YOUTUBE_API_KEY is not set, so live YouTube data is unavailable. "
              "Use the web search route in references/trend-research.md instead.", file=sys.stderr)
        return EXIT_NO_KEY
    try:
        report = find_outliers(args, key, datetime.now(timezone.utc))
    except ApiError as error:
        print(error, file=sys.stderr)
        return EXIT_API_ERROR
    if args.openings:
        report["note"] = add_openings(report["results"], args.lang)
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.json else to_markdown(report))
    return 0


if __name__ == "__main__":
    # Windows consoles often default to an encoding that cannot print Bangla.
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
