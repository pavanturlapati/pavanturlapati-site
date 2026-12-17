"""Refresh the static music catalog from the channel's Videos tab, excluding Shorts."""
import json
import re
from pathlib import Path
from urllib.request import urlopen

from yt_dlp import YoutubeDL

root = Path(__file__).resolve().parents[1]
catalog = root / "data/music.json"
with YoutubeDL({"extract_flat": True, "quiet": True, "ignoreerrors": False}) as yt:
    playlist = yt.extract_info("https://www.youtube.com/@ptmusic56/videos", download=False)

songs = {}
for entry in playlist["entries"]:
    key = entry["id"]
    if not re.fullmatch(r"[\w-]{11}", key, re.ASCII) or not entry.get("title"):
        raise ValueError("Incomplete YouTube metadata")
    if "/shorts/" in entry.get("url", "") or entry.get("live_status") in ("is_live", "is_upcoming"):
        continue
    parts = [s.strip() for s in entry["title"].split("|") if s.strip()]
    if parts[-1] == "Pavan T":
        parts.pop()
    songs[key] = {"id": key, "title": parts[0], "subtitle": " · ".join(parts[1:])}

if not songs:
    raise RuntimeError("Empty playlist, keeping previous catalog")
previous = json.loads(catalog.read_text(encoding="utf8")) if catalog.exists() else []
if len(songs) < len(previous) * 0.8:
    raise RuntimeError("Unexpectedly short playlist, review before replacing catalog")

for key in songs:
    image = root / "public" / (key + ".jpg")
    if image.exists():
        continue
    with urlopen(f"https://i.ytimg.com/vi/{key}/mqdefault.jpg", timeout=25) as response:
        content = response.read()
    if not content.startswith(b"\xff\xd8") or not content.endswith(b"\xff\xd9"):
        raise ValueError(f"Invalid thumbnail for {key}")
    image.write_bytes(content)

catalog.write_text(json.dumps(list(songs.values()), ensure_ascii=False, indent=2) + "\n", encoding="utf8")
print(f"Synced {len(songs)} music videos")
