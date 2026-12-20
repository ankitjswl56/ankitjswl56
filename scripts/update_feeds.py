"""Refresh the README's latest articles and videos.

Reads the RSS feed of jaiswalankit.com.np (dates), its llms.txt (the short,
plain article titles) and the public YouTube feed of @ankitjswl56, and
rewrites the blocks between the ARTICLES and VIDEOS markers in README.md. Standard library only; run daily by
.github/workflows/update-feeds.yml.
"""

import html
import re
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path

README = Path(__file__).resolve().parent.parent / "README.md"
RSS = "https://www.jaiswalankit.com.np/rss.xml"
LLMS = "https://www.jaiswalankit.com.np/llms.txt"
YOUTUBE = "https://www.youtube.com/feeds/videos.xml?channel_id=UCBuDvEXjFng743yg-k10aQw"
ARTICLES = 5
VIDEOS = 3


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "profile-readme-updater"})
    with urllib.request.urlopen(req, timeout=30) as res:
        return res.read()


def short_titles() -> dict[str, str]:
    """Article URL -> its short title, from the "Engineering articles" list in llms.txt."""
    try:
        text = fetch(LLMS).decode()
    except OSError:
        return {}
    part = text.split("## Engineering articles", 1)[-1].split("\n## ", 1)[0]
    return {url: title for title, url in re.findall(r"^- \[(.+?)\]\((\S+?)\)", part, re.M)}


def articles() -> str:
    short = short_titles()
    root = ET.fromstring(fetch(RSS))
    items = []
    for it in root.iter("item"):
        when = parsedate_to_datetime(it.findtext("pubDate", ""))
        link = it.findtext("link", "").strip()
        items.append((when, short.get(link, it.findtext("title", "").strip()), link))
    items.sort(reverse=True)
    return "\n".join(f"- [{t}]({l}) <sub>· {d:%b %Y}</sub>" for d, t, l in items[:ARTICLES])


def videos() -> str:
    ns = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
    root = ET.fromstring(fetch(YOUTUBE))
    cells = []
    for e in root.findall("a:entry", ns)[:VIDEOS]:
        vid = e.findtext("yt:videoId", "", ns)
        title = html.escape(e.findtext("a:title", "", ns).strip(), quote=True)
        cells.append(
            f'<a href="https://www.youtube.com/watch?v={vid}" title="{title}">'
            f'<img src="https://i.ytimg.com/vi/{vid}/hqdefault.jpg" width="32%" alt="{title}" /></a>'
        )
    return '<p align="center">\n' + "\n".join(cells) + "\n</p>"


def replace(text: str, name: str, body: str) -> str:
    pattern = re.compile(rf"(<!-- {name}:START -->)(.*?)(<!-- {name}:END -->)", re.S)
    return pattern.sub(lambda m: f"{m.group(1)}\n{body}\n{m.group(3)}", text)


def main() -> None:
    text = README.read_text()
    new = replace(text, "ARTICLES", articles())
    new = replace(new, "VIDEOS", videos())
    if new != text:
        README.write_text(new)
        print("README updated")
    else:
        print("No changes")


if __name__ == "__main__":
    main()
