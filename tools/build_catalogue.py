"""Writes the list of every one-shot in the library, for people (README.md) and for the maker (catalogue.json).

    python build_catalogue.py <repository> <commit> <output folder>

catalogue.json names every file with its size and fingerprint at one commit, so the maker downloads only the game that
was picked and can tell when a file is not the one that was checked. A one-shot that fails the check is left out.

Standard library only.
"""
import hashlib
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import shared_check  # noqa: E402

SHOWN = ("slug", "oneshot", "version", "title", "summary", "level", "players", "hours", "credit", "pictures", "shared")


def catalogue(repo, commit):
    """(the catalogue, what was left out and why)."""
    games, left_out = [], []
    folders = [p for p in sorted((pathlib.Path(repo) / "one-shots").iterdir()) if p.is_dir()]
    for folder in folders:
        errors, _ = shared_check.check(folder)
        if errors:
            left_out.append(f"{folder.name}: {errors[0]}")
            continue
        about = shared_check.read_json(folder / "about.json")
        files = [{"path": p.relative_to(folder).as_posix(), "size": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
                 for p in sorted(folder.rglob("*")) if p.is_file()]
        games.append({**{k: about[k] for k in SHOWN}, "files": files})
    rules = hashlib.sha256(pathlib.Path(shared_check.__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    return {"format": shared_check.FORMAT, "commit": commit, "check": rules, "one_shots": games}, left_out


def page(data, repo_url):
    show = shared_check.plain
    out = ["# Every shared one-shot", "", "This page is written automatically each time a one-shot is added. "
           f"To run one, or to share your own, start at the [library's front page]({repo_url}#readme).", ""]
    if not data["one_shots"]:
        return "\n".join([*out, "No one-shots have been shared yet.", ""])
    out += ["| One-shot | Level | Players | Hours | By | Pictures |", "|---|---:|---:|---:|---|---|"]
    for g in sorted(data["one_shots"], key=lambda g: (g["level"], g["title"].lower())):
        out.append(f"| [{show(g['title'])}]({repo_url}/tree/main/one-shots/{g['slug']}) | {g['level']} | {g['players']} | {g['hours']} | "
                   f"{show(g['credit'])} | {shared_check.PICTURES[g['pictures']]} |")
    return "\n".join([*out, ""])


def main(argv):
    if len(argv) != 4:
        print(__doc__.split("\n\n")[1])
        return 2
    data, left_out = catalogue(argv[1], argv[2])
    out = pathlib.Path(argv[3])
    out.mkdir(parents=True, exist_ok=True)
    (out / "catalogue.json").write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    (out / "README.md").write_text(page(data, "https://github.com/dcordle/dnd5.5-one-shot-library"), encoding="utf-8", newline="\n")
    print(f"{len(data['one_shots'])} one-shots listed.")
    print("".join(f"LEFT OUT {x}\n" for x in left_out), end="")
    return 1 if left_out else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv))
