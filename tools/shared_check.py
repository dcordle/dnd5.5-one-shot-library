"""Checks a one-shot that a GM wants to share, before anyone else opens it.

    python shared_check.py <one-shot folder> [<the folder it replaces>]

A shared one-shot is plain data and pictures: no scripts, no finished Foundry zip, nothing private. The maker runs this
file on the GM's computer before sharing and again on anything it downloads, and the library runs it on every pull
request. The library's copy is the original. The maker carries the same file byte for byte, so change it there too.

Errors stop a one-shot. Warnings are for a person to judge. No check can prove that somebody wrote something themselves.

Standard library only.
"""
import json
import pathlib
import re
import sys
import uuid

FORMAT = 1  # raise it when a shared folder changes meaning
LICENSE = "GPL-3.0-or-later"  # the same as the maker's
PICTURES = {"none": "No pictures", "own": "Pictures by the author", "ai": "Pictures made with AI", "mixed": "Some pictures made with AI"}
ATTRIBUTION = ('This work includes material from the System Reference Document 5.2.1 ("SRD 5.2.1") by Wizards of the Coast LLC, '
               "available at https://www.dndbeyond.com/srd. The SRD 5.2.1 is licensed under the Creative Commons Attribution 4.0 "
               "International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.")

DATA = ("about.json", "brief.json", "layout.json", "dungeon.json")
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
ART = re.compile(r"art/(?:furniture/)?[a-z0-9][a-z0-9_-]{0,79}\.(?:webp|png|jpg|jpeg)")
MAX_FILES = 200
MAX_DATA = 1_000_000
MAX_PICTURE = 15_000_000
MAX_TOTAL = 60_000_000
MAX_TEXT = 6_000
MAX_DEPTH = 20
# The build walks over every square of a room and plays out every fight, so a huge number could freeze the computer it runs on.
MAX_NUMBER = 1_000
MAX_SQUARES = 200
MAX_COUNT = 40
MAX_THINGS = 400  # every monster and piece of furniture together
MAX_ROOMS = 30
KEY = re.compile(r"[a-z0-9][a-z0-9_-]{0,59}")  # a token's name, which becomes a file name

ABOUT = {"format": int, "slug": str, "oneshot": str, "version": str, "title": str, "summary": str, "level": int, "players": int, "hours": int,
         "credit": str, "license": str, "own_work": bool, "pictures": str, "maker": str, "shared": str, "based_on": list}
BRIEF = {"party_level", "party_size", "session_hours", "premise", "boss", "puzzle_vault", "timed_escape", "quest_giver_on", "dndbeyond_urls"}

SECRETS = {
    "an API key": re.compile(r"\bsk-[A-Za-z0-9_-]{16,}|\bAIza[A-Za-z0-9_-]{30,}|\bAKIA[A-Z0-9]{16}\b|\bxox[abprs]-[A-Za-z0-9-]{10,}"),
    "a GitHub token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}|\bgithub_pat_[A-Za-z0-9_]{20,}"),
    "a private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
}
PRIVATE = {
    "an email address": re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b"),
    "a folder on someone's computer": re.compile(r"\b[A-Za-z]:[\\/]+Users[\\/]|/(?:home|Users)/[\w.-]+/", re.I),
    "a player's character link": re.compile(r"dndbeyond\.com/(?:profile/|characters?/)", re.I),
}
# Text that would do something in Foundry or on a web page. The build turns dice and saves into buttons by itself.
ACTIVE = {
    "an HTML tag": re.compile(r"<[/!?a-z]", re.I),
    "a Foundry command": re.compile(r"\[\[|@[A-Za-z]+\[|&(?:amp;)?Reference\["),
    "a web link": re.compile(r"\b(?:https?|ftp|file)://|\bjavascript:|\bdata:\w+/|\bwww\.", re.I),
}
# Well-known names from Wizards of the Coast that are not in the SRD 5.2.1. A warning, because a name alone can be innocent.
NOT_IN_SRD = ("artificer", "baldur's gate", "beholder", "bigby", "bullywug", "carrion crawler", "critical role", "demogorgon", "displacer beast",
              "dragonlance", "drizzt", "eberron", "elminster", "faerun", "faerûn", "forgotten realms", "githyanki", "githzerai", "greyhawk", "illithid",
              "kuo-toa", "mind flayer", "mordenkainen", "neverwinter", "ravenloft", "slaad", "spelljammer", "strahd", "tasha", "umber hulk", "vecna",
              "volo", "warforged", "waterdeep", "xanathar", "yuan-ti")


def read_json(path):
    """The file's data. Refuses what Python would read and other programs would not, such as NaN or a key given twice."""
    def pairs(items):
        out = dict(items)
        if len(out) != len(items):
            raise ValueError("the same field is written twice")
        return out

    def constant(name):
        raise ValueError(f"{name} is not a number")
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=pairs, parse_constant=constant)


def texts(value, where, depth=0):
    """(place, text) for every piece of text in `value`, field names included."""
    if depth > MAX_DEPTH:
        raise ValueError(f"{where} is nested too deeply")
    if isinstance(value, str):
        yield where, value
    elif isinstance(value, dict):
        for k, v in value.items():
            yield f"{where} (a field name)", k
            yield from texts(v, f"{where}.{k}"[:200], depth + 1)
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from texts(v, f"{where}[{i}]", depth + 1)


NEXT_MARK = re.compile(rb"\xff[^\x00\xd0-\xd7\xff]", re.S)  # inside a scan, FF is followed by 00 or a restart mark


def numbers(value):
    if isinstance(value, (dict, list)):
        for v in value.values() if isinstance(value, dict) else value:
            yield from numbers(v)
    elif isinstance(value, (int, float)):
        yield value


def size_errors(layout, dungeon):
    """What could freeze or mislead the build. The maker's own checks look at everything else when it builds the game."""
    errors = [f"{name}.json has a number over {most:,}" for name, data, most in (("layout", layout, MAX_SQUARES), ("dungeon", dungeon, MAX_NUMBER))
              if not all(abs(n) <= most for n in numbers(data))]
    if any(len(data.get("rooms", ())) > MAX_ROOMS for data in (layout, dungeon) if isinstance(data.get("rooms", ()), (list, dict, tuple))):
        errors.append(f"there are more than {MAX_ROOMS} rooms")
    page = layout.get("page")
    sides = [page.get(k) for k in ("squares_w", "squares_h")] if isinstance(page, dict) else [None]
    if not all(type(n) is int and 0 < n <= MAX_SQUARES for n in sides):
        errors.append(f"layout.json needs a page of 1 to {MAX_SQUARES} squares each way")

    def counts(value):
        if isinstance(value, dict):
            if "count" in value:
                yield value["count"]
            for v in value.values():
                yield from counts(v)
        elif isinstance(value, list):
            for v in value:
                yield from counts(v)
    all_counts = list(counts(dungeon))
    if any(type(n) is not int or not 0 < n <= MAX_COUNT for n in all_counts):
        errors.append(f"a count in dungeon.json must be a whole number from 1 to {MAX_COUNT}")
    elif sum(all_counts) > MAX_THINGS:
        errors.append(f"dungeon.json places more than {MAX_THINGS} monsters and pieces of furniture")
    monsters = dungeon.get("monsters", {})
    if not isinstance(monsters, dict):
        return [*errors, "dungeon.monsters must be an object"]
    errors += [f"dungeon.monsters.{k}.token_key must be small letters, numbers, - and _" for k, m in monsters.items()
               if not (isinstance(m, dict) and isinstance(m.get("token_key"), str) and KEY.fullmatch(m["token_key"]))]
    return errors


# The parts that draw a picture. Every other part is hidden text, a place, a prompt or a program's own data.
DRAWS = {"png": (b"IHDR", b"PLTE", b"tRNS", b"gAMA", b"cHRM", b"sRGB", b"iCCP", b"cICP", b"sBIT", b"bKGD", b"pHYs", b"IDAT", b"IEND"),
         "webp": (b"VP8X", b"VP8 ", b"VP8L", b"ALPH", b"ICCP"),
         "jpg": tuple(bytes([n]) for n in (0xE0, 0xE2, 0xEE, 0xDB, 0xDD, 0xC4, 0xC0, 0xC1, 0xC2, 0xDA, 0xD9))}


def picture_kind(name):
    return name.rsplit(".", 1)[-1].replace("jpeg", "jpg")


def picture_parts(data, kind):
    """[(name, start, end)] of a picture's parts in order, or None when they don't add up to the whole file."""
    return {"png": png_parts, "webp": webp_parts, "jpg": jpeg_parts}[kind](data)


def picture_problem(data, name):
    """What is wrong with a picture file, or None. Camera and prompt details inside a picture can say where or how it was made."""
    kind = picture_kind(name)
    if not {"png": data.startswith(b"\x89PNG\r\n\x1a\n"), "webp": data[:4] == b"RIFF" and data[8:12] == b"WEBP",
            "jpg": data.startswith(b"\xff\xd8\xff")}[kind]:
        return f"is not really a {kind} picture"
    parts = picture_parts(data, kind)
    if parts is None:
        return "is damaged, or has something added after the picture"
    return "still has hidden details inside it, such as where it was made" if any(p[0] not in DRAWS[kind] for p in parts) else None


def png_parts(data):
    """[(name, start, end)] of a PNG's parts, or None when they do not add up to the whole file."""
    out, at = [], 8
    while at + 12 <= len(data):
        end = at + 12 + int.from_bytes(data[at:at + 4], "big")
        name = data[at + 4:at + 8]
        if end > len(data):
            return None
        out.append((name, at, end))
        at = end
        if name == b"IEND":
            break
    return out if out and out[-1][0] == b"IEND" and at == len(data) else None


def webp_parts(data):
    out, at = [], 12
    if int.from_bytes(data[4:8], "little") + 8 != len(data):
        return None
    while at + 8 <= len(data):
        size = int.from_bytes(data[at + 4:at + 8], "little")
        end = at + 8 + size + size % 2
        if end > len(data):
            return None
        out.append((data[at:at + 4], at, end))
        at = end
    return out if out and at == len(data) else None


def jpeg_parts(data):
    out, at = [], 2
    while at + 2 <= len(data) and data[at] == 0xFF:
        mark = data[at + 1:at + 2]
        if mark == b"\xd9":  # the end of the picture has to be the end of the file
            out.append((mark, at, at + 2))
            return out if at + 2 == len(data) else None
        end = at + 2 + int.from_bytes(data[at + 2:at + 4], "big")
        if end > len(data) or end < at + 4:
            return None
        if mark == b"\xda":  # a scan runs to the next mark; a picture can have several, with other parts between them
            found = NEXT_MARK.search(data, end)
            if not found:
                return None
            end = found.start()
        out.append((mark, at, end))
        at = end
    return None


def plain(text):
    """Text that is safe to show in Markdown on GitHub: one line, with nothing that turns into a link, a picture or a mention."""
    text = re.sub(r"([\\`*_{}\[\]()#|~!])", r"\\\1", " ".join(text.split()))
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("@", "@\u200b")


def facts(about):
    return f"Level {about['level']}, {about['players']} players, {about['hours']} hours"


def readme(about, has_map):
    """The one-shot's own page on GitHub. It is always written from about.json, so it can hold nothing else."""
    out = [f"# {plain(about['title'])}", "", f"**{facts(about)}.** By {plain(about['credit'])}.", "", plain(about["summary"]), ""]
    if has_map:
        out += ["![The map](art/map.webp)", ""]
    out += ["**For the GM only:** the files here give away the whole adventure.", "", "## Run it", "",
            f"With the one-shot maker installed, type `/one-shot-library` and ask for `{about['slug']}`.", "", "## Credit and license", "",
            f"{plain(about['title'])}, copyright {about['shared'][:4]} {plain(about['credit'])}. You may use, change and share it under the "
            "[GNU General Public License](https://www.gnu.org/licenses/gpl-3.0.html), version 3 or any later version. Keep the author's name with it, and "
            "share any changed copy under the same license. It comes without any warranty.", ""]
    if about["based_on"]:
        out += ["It is based on:", "", *(f"- {plain(x)}" for x in about["based_on"]), ""]
    out += [f"{PICTURES[about['pictures']]}.", "", ATTRIBUTION, ""]
    return "\n".join(out)


def about_errors(about, folder_name):
    if not isinstance(about, dict):
        return ["about.json must be an object"]
    errors = [f"about.json has a field it should not: {k}" for k in sorted(set(about) - set(ABOUT))]
    for key, kind in ABOUT.items():
        if key not in about:
            errors.append(f"about.json has no {key}")
        elif type(about[key]) is not kind:
            errors.append(f"about.json: {key} must be {({int: 'a whole number', str: 'text', bool: 'true or false', list: 'a list'})[kind]}")
    if errors:
        return errors
    if about["format"] != FORMAT:
        errors.append(f"about.json is format {about['format']}, and this check knows format {FORMAT}. Update the one-shot maker")
    if about["slug"] != folder_name or not SLUG.fullmatch(about["slug"]) or len(about["slug"]) > 60:
        errors.append("the folder's name must be the slug in about.json: small letters, numbers and single hyphens, 60 at most")
    for key in ("oneshot", "version"):
        try:
            uuid.UUID(about[key])
        except ValueError:
            errors.append(f"about.json: {key} is not an id the maker wrote")
    for key, most in (("title", 100), ("summary", 600), ("credit", 80), ("maker", 20)):
        if not about[key].strip() or len(about[key]) > most:
            errors.append(f"about.json: {key} must be 1 to {most} letters long")
    for key, low, high in (("level", 1, 20), ("players", 1, 10), ("hours", 1, 12)):
        if not low <= about[key] <= high:
            errors.append(f"about.json: {key} must be {low} to {high}")
    if about["license"] != LICENSE:
        errors.append(f"about.json: license must be {LICENSE}")
    if about["own_work"] is not True:
        errors.append("the author has not confirmed that this is theirs to share")
    if about["pictures"] not in PICTURES:
        errors.append(f"about.json: pictures must be one of {', '.join(PICTURES)}")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", about["shared"]):
        errors.append("about.json: shared must be a date such as 2027-01-31")
    if len(about["based_on"]) > 20 or not all(isinstance(x, str) and 0 < len(x) <= 250 for x in about["based_on"]):
        errors.append("about.json: based_on must be a short list of credits")
    return errors


def check(folder, replaces=None):
    """(errors, warnings) for one shared one-shot. `replaces` is the published folder of the same name, if there is one."""
    folder = pathlib.Path(folder)
    errors, warnings, total, pictures = [], [], 0, []
    if not folder.is_dir() or folder.is_symlink():
        return [f"{folder} is not a folder"], []
    for path in sorted(folder.rglob("*")):
        name = path.relative_to(folder).as_posix()
        if path.is_symlink():
            errors.append(f"{name} is a link to somewhere else")
        elif path.is_file():
            size = path.stat().st_size
            total += size
            if ART.fullmatch(name):
                pictures.append(path)
                if size > MAX_PICTURE:
                    errors.append(f"{name} is {size / 1e6:.0f} MB. A picture may be {MAX_PICTURE / 1e6:.0f} MB")
            elif name not in (*DATA, "README.md"):
                errors.append(f"{name} may not be shared. Only the one-shot's own data and pictures can be")
            elif size > MAX_DATA:
                errors.append(f"{name} is too large")
        elif not path.is_dir():
            errors.append(f"{name} is not an ordinary file")
    errors += [f"{name} is missing" for name in (*DATA, "README.md") if not (folder / name).is_file()]
    if len(pictures) > MAX_FILES:
        errors.append(f"there are {len(pictures)} pictures. The most is {MAX_FILES}")
    if total > MAX_TOTAL:
        errors.append(f"the one-shot is {total / 1e6:.0f} MB. The most is {MAX_TOTAL / 1e6:.0f} MB")
    if errors:
        return errors, warnings

    data = {}
    for name in DATA:
        try:
            data[name] = read_json(folder / name)
            found = list(texts(data[name], name[:-5]))
        except (ValueError, RecursionError) as e:
            errors.append(f"{name} can't be read: {e}")
            continue
        if not isinstance(data[name], dict):
            errors.append(f"{name} must be an object")
        for where, text in found:
            if len(text) > MAX_TEXT:
                errors.append(f"{where} is {len(text)} letters long. The most is {MAX_TEXT}")
            errors += [f"{where} holds {what}" for rules in (SECRETS, PRIVATE, ACTIVE) for what, rule in rules.items() if rule.search(text)]
            low = text.lower().replace("’", "'")
            warnings += [f"{where} says \"{n}\", which is not in the SRD" for n in NOT_IN_SRD if re.search(rf"(?<!\w){re.escape(n)}(?:s|es)?(?!\w)", low)]
    if errors:
        return errors, warnings

    about, brief = data["about.json"], data["brief.json"]
    errors += about_errors(about, folder.resolve().name)
    if errors:
        return errors, warnings
    errors += [f"brief.json has a field it should not: {k}" for k in sorted(set(brief) - BRIEF)]
    if brief.get("dndbeyond_urls"):
        errors.append("brief.json still has the players' D&D Beyond links")
    for mine, theirs in (("level", "party_level"), ("players", "party_size"), ("hours", "session_hours")):
        if about[mine] != brief.get(theirs):
            errors.append(f"about.json and brief.json disagree on {mine}")
    if about["title"] != data["dungeon.json"].get("title"):
        errors.append("about.json and dungeon.json have different titles")
    errors += size_errors(data["layout.json"], data["dungeon.json"])
    for path in pictures:
        problem = picture_problem(path.read_bytes(), path.name)
        if problem:
            errors.append(f"{path.relative_to(folder).as_posix()} {problem}")
    if pictures and about["pictures"] == "none":
        errors.append("about.json says there are no pictures, but there are")
    if (folder / "README.md").read_text(encoding="utf-8") != readme(about, (folder / "art" / "map.webp").is_file()):
        errors.append("README.md is not the page the maker writes from about.json")
    if replaces and (pathlib.Path(replaces) / "about.json").is_file():
        if read_json(pathlib.Path(replaces) / "about.json").get("oneshot") != about["oneshot"]:
            errors.append(f"another one-shot is already called {about['slug']}. Give this one a different name")
    if not pictures:
        warnings.append("it has no pictures, so whoever runs it has to make the map art and tokens")
    return errors, warnings


def main(argv):
    if len(argv) not in (2, 3):
        print(__doc__.split("\n\n")[1])
        return 2
    errors, warnings = check(*argv[1:])
    print("\n".join([f"STOP: {e}" for e in errors] + [f"LOOK AT: {w}" for w in warnings]) or "Nothing wrong found.")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv))
