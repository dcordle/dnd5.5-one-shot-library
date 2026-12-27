"""Checks a pull request to the library.

    python check_pull_request.py <main> <pull request>

Both are folders holding a whole copy of the repository. This file always runs from `main`, so a pull request can't
change the rules it is checked by. Everything in the pull request is only read, never run. Writes a summary for GitHub
when it runs there.

Standard library only.
"""
import filecmp
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import shared_check  # noqa: E402

GAMES = "one-shots"


def files(root):
    """{path: file} for everything in the copy except Git's own folder."""
    root = pathlib.Path(root)
    return {p.relative_to(root).as_posix(): p for p in root.rglob("*")
            if (p.is_symlink() or not p.is_dir()) and p.relative_to(root).parts[0] != ".git"}


def changed(main, pull):
    """Every path that was added, changed or removed."""
    old, new = files(main), files(pull)
    return sorted(n for n in old.keys() | new.keys() if n not in old or n not in new or old[n].is_symlink() or new[n].is_symlink()
                  or not filecmp.cmp(old[n], new[n], shallow=False))


def review(main, pull):
    main, pull = pathlib.Path(main), pathlib.Path(pull)
    errors, warnings, games = [], [], set()
    for name in changed(main, pull):
        parts = name.split("/")
        if parts[0] != GAMES or len(parts) == 2 and parts[1] == ".gitkeep":
            warnings.append(f"{name} is part of the library itself, not a one-shot. Only the owner should change it")
        elif len(parts) == 2:
            errors.append(f"{name} must be inside a folder of its own")
        else:
            games.add(parts[1])
    if len(games) > 1:
        errors.append(f"this changes {len(games)} one-shots ({', '.join(sorted(games))}). Send one at a time")
    for slug in sorted(games):
        if not (pull / GAMES / slug).exists():
            warnings.append(f"{slug} is removed")
            continue
        old = main / GAMES / slug
        bad, look = shared_check.check(pull / GAMES / slug, old if old.is_dir() else None)
        errors += [f"{slug}: {e}" for e in bad]
        warnings += [f"{slug}: {w}" for w in look]
        if old.is_dir():
            warnings.append(f"{slug} is already in the library. Make sure this comes from its author")
    return errors, warnings


def report(errors, warnings):
    out = ["## " + ("This can't go in yet" if errors else "The automatic checks passed"), ""]
    if errors:
        out += ["Fix these:", "", *(f"- {shared_check.plain(e)}" for e in errors), ""]
    if warnings:
        out += ["For the owner to look at:", "", *(f"- {shared_check.plain(w)}" for w in warnings), ""]
    return "\n".join(out + ["No check can prove that text or pictures are original. A person has to read it before it goes in.", ""])


def main(argv):
    if len(argv) != 3:
        print(__doc__.split("\n\n")[1])
        return 2
    errors, warnings = review(*argv[1:])
    text = report(errors, warnings)
    print(text)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(text)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv))
