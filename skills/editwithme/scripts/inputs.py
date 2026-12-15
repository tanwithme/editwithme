"""Read the maker's inputs. No network requests or cross-project preference store."""

import json
import os
import re
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import media
from media import need
from plan import keys, label, read

PLATFORMS = {
    "Instagram": (
        "instagram.com",
        "www.instagram.com",
        "m.instagram.com",
        "instagr.am",
    ),
    "TikTok": (
        "tiktok.com",
        "www.tiktok.com",
        "m.tiktok.com",
        "vm.tiktok.com",
        "vt.tiktok.com",
    ),
    "YouTube": (
        "youtube.com",
        "www.youtube.com",
        "m.youtube.com",
        "youtu.be",
        "music.youtube.com",
    ),
}


def youtube_start(parts):
    """A cue to check in the player. The page remains authoritative."""
    for field in (parts.query, parts.fragment):
        params = parse_qs(field)
        for key in ("t", "start"):
            value = params.get(key, [""])[0].lower()
            if re.fullmatch(r"[0-9]{1,7}", value):
                return int(value)
            units = re.fullmatch(r"(?:(\d{1,3})h)?(?:(\d{1,4})m)?(?:(\d{1,7})s)?", value)
            if units and value:
                hours, minutes, seconds = (int(n or 0) for n in units.groups())
                return hours * 3600 + minutes * 60 + seconds
    return None


def reference(source):
    """Route one link or inspect one accessible local clip. Never open a URL here."""
    need(0 < len(source) <= 8192 and source.isprintable(), "Use one link or video path.")
    parts = urlsplit(source)
    if not parts.scheme or (os.name == "nt" and len(parts.scheme) == 1):
        path = Path(source)
        need(
            path.suffix.lower() in media.VIDEO,
            "Use a local video or an HTTPS reference link.",
        )
        return {
            "kind": "local video",
            "media": media.describe(path),
            "review": "Metadata only. Watch and listen to the passage before borrowing an idea.",
        }
    need(
        parts.scheme == "https"
        and parts.hostname
        and parts.username is None
        and parts.password is None
        and parts.port in (None, 443)
        and "\\" not in parts.netloc,
        "Use a normal HTTPS share link without credentials.",
    )
    platform = next((k for k, hosts in PLATFORMS.items() if parts.hostname in hosts), None)
    need(
        platform,
        "Use an Instagram, TikTok or YouTube share link, or supply a local excerpt.",
    )
    # Don't echo tokens, handles or tracking parameters into notes or logs.
    return {
        "kind": "reference link",
        "platform": platform,
        "start_seconds": youtube_start(parts) if platform == "YouTube" else None,
        "review": "Unwatched. Use the original link in an authorized player. Confirm the post "
        "and the passage. If unavailable, work from the maker’s description or ask for an excerpt.",
    }


def checked_rule(rule):
    keys(rule, "when do because", "unless", "taste rule")
    return {k: label(v, k).strip() for k, v in rule.items()}


def taste(project, save=None, when=None, action=None, because=None, unless=None):
    """One human-editable file per requested rule, inside the named project only."""
    root = Path(project).resolve()
    need(root.is_dir(), "Choose the existing private project folder.")
    folder = root / ".editwithme"
    need(not folder.is_symlink(), "Keep taste rules in this project.")
    if save is None:
        need(
            all(x is None for x in (when, action, because, unless)),
            "Use --save with a new name only when the maker asks to remember a rule.",
        )
        rules = {}
        for path in sorted(folder.glob("*.json")):
            need(not path.is_symlink() and path.is_file(), "Expected a local rule file.")
            rules[path.stem] = checked_rule(read(path))
        return {"rules": rules}

    need(
        re.fullmatch(r"[a-z0-9][a-z0-9-]{0,55}", save),
        "Use a short rule name with lowercase letters, numbers and hyphens.",
    )
    data = {"when": when, "do": action, "because": because}
    if unless is not None:
        data["unless"] = unless
    rule = checked_rule(data)
    folder.mkdir(mode=0o700, exist_ok=True)
    ignore = folder / ".gitignore"
    if not ignore.is_symlink() and not ignore.exists():
        with ignore.open("x", encoding="utf-8") as f:
            f.write("*\n")
    target = folder / (save + ".json")
    with open(target, "x", encoding="utf-8", opener=lambda p, flags: os.open(p, flags, 0o600)) as f:
        json.dump(rule, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return {"saved": target.name, "scope": "this project"}
