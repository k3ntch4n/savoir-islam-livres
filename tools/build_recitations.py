#!/usr/bin/env python3
"""Construit recitations_catalog.json : les vidéos des récitateurs du Coran
listés dans content.json (clé "reciters").

- Récitateur sans "playlists" : toutes ses vidéos publiées, triées par
  quran_filter.is_quran (pas de nasheed, poème, doua, adhan...).
- Récitateur avec "playlists" : seulement ces playlists, dans leur ordre, sans
  tri (chaîne 100 % Coran rangée en playlists).

Format : {"generated_at", "channels": [{handle, title, videos}],
          "playlists": [{id, title, channel, videos: [ids]}]}

L'API YouTube renvoie parfois une liste « uploads » incomplète sur les grosses
chaînes : les vidéos déjà connues sont donc gardées (fusion avec le fichier
précédent). Les vidéos supprimées sont écartées par le site
(scripts/detect-unavailable.mjs).

Quota : 1 unité par chaîne + 1 par page de 50 vidéos. Jamais search.list.

Usage : YT_API_KEY=... python tools/build_recitations.py
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone

from build_catalog import (ROOT, HttpError, build, fetch_playlist_videos,
                           handle_from_url, resolve_uploads_playlist)

sys.path.insert(0, str(ROOT))
from quran_filter import is_quran  # noqa: E402

CONTENT_JSON = ROOT / "content.json"
OUT = ROOT / "recitations_catalog.json"
UNAVAILABLE = {"private video", "deleted video"}


def main() -> int:
    api_key = os.environ.get("YT_API_KEY")
    if not api_key:
        sys.exit("Variable d'environnement YT_API_KEY absente.")
    reciters = json.loads(CONTENT_JSON.read_text(encoding="utf-8")).get("reciters", [])
    yt = build("youtube", "v3", developerKey=api_key, cache_discovery=False)
    previous = {}
    if OUT.exists():
        for c in json.loads(OUT.read_text(encoding="utf-8")).get("channels", []):
            previous[c["handle"].lower()] = c["videos"]

    channels, playlists = [], []
    for r in reciters:
        handle = handle_from_url(r.get("url", ""))
        if not handle:
            print(f"  ! pas de handle : {r.get('name')}, sauté.")
            continue
        print(f"@{handle} …", end=" ", flush=True)
        try:
            title, uploads = resolve_uploads_playlist(yt, handle)
            if not uploads:
                print("introuvable, sauté.")
                continue
            if r.get("playlists"):
                videos, seen = [], set()
                for pl in r["playlists"]:
                    vids = [v for v in fetch_playlist_videos(yt, pl["id"])
                            if v["title"].lower() not in UNAVAILABLE]
                    playlists.append({"id": pl["id"], "title": pl["title"],
                                      "channel": r["name"], "videos": [v["id"] for v in vids]})
                    videos += [v for v in vids if not (v["id"] in seen or seen.add(v["id"]))]
                print(f"{len(r['playlists'])} playlist(s), {len(videos)} vidéos.")
            else:
                all_v = fetch_playlist_videos(yt, uploads)
                merged = {v["id"]: v for v in previous.get(handle.lower(), [])}
                merged.update({v["id"]: v for v in all_v})
                videos = [v for v in merged.values()
                          if v["title"].lower() not in UNAVAILABLE and is_quran(v["title"])]
                videos.sort(key=lambda v: v["date"], reverse=True)
                print(f"{len(videos)} récitations gardées ({len(all_v)} vidéos lues).")
        except HttpError as e:
            print(f"erreur API ({e.status_code}), sauté.")
            continue
        channels.append({"handle": handle, "title": title, "videos": videos})

    if not channels:
        sys.exit("Aucune vidéo récupérée : fichier inchangé.")
    OUT.write_text(json.dumps({
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "channels": channels,
        "playlists": playlists,
    }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"Écrit {OUT.name} — {sum(len(c['videos']) for c in channels)} vidéos.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
