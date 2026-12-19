"""Compare the English Markdown with the original sources, including comments."""

from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
TAG = "v1.0-before-redesign"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def body(source):
    if not source.startswith(b"---\n"):
        raise ValueError("Missing front matter")
    return source.split(b"\n---\n", 1)[1]


def main():
    paths = git("ls-tree", "-rz", "--name-only", TAG).decode().split("\0")
    originals = {path: git("show", f"{TAG}:{path}") for path in paths if path.endswith(".md")}
    total = len(originals)
    home = body(originals.pop("index.md"))
    cv = originals.pop("sub1/index.md")
    papers = originals.pop("sub2/index.md")
    puzzles = originals.pop("sub4/index.md")

    # Match each excerpt to its destination without normalizing whitespace.
    archive = home[home.index(b"## **IwaXiv**"):home.index(b"<!--")]
    research = home[home.index(b"## **Information**"):home.index(b"## **Others**")]
    access = home[home.index(b"## **Access**"):]
    teaching = cv[cv.index(b"## **Teaching**"):]
    notes = papers[papers.index(b"# **Note**"):papers.index(b"# **Papers and preprints in other fields**"):]
    others = puzzles[puzzles.index(b"# **Others**"):]

    moved = {
        "index.md": home.replace(archive, b"", 1).replace(research, b"", 1).removesuffix(access),
        "pages/01_profile.md": cv.removesuffix(teaching) + access,
        "pages/02_research.md": research,
        "pages/03_publications.md": papers.replace(notes, b"", 1),
        "pages/04_talks.md": originals.pop("sub3/index.md"),
        "pages/05_lectures.md": teaching,
        "pages/06_notes.md": notes,
        "pages/08_links.md": originals.pop("sub5/index.md"),
        "pages/09_puzzles.md": puzzles.removesuffix(others),
        "pages/10_others.md": others,
    }
    # The new headings and navigation links are the only additions to the home page.
    moved["index.md"] = (moved["index.md"]
        .replace(b"\nThere", b"\n## **OpenAI Math Digest Comics**\n\nThere", 1)
        .replace(b"\n<!--\n", b"\n- [Folio World Guide](https://masataka123.github.io/OpenAI-Math-Digest/en/folio/)\n\n<!--\n", 1)
        .replace(b"\n\n**I do not accept", b"\n- [Access & Lunch Map](/blog3_e/sub1/#access)\n\n## **Prospective Students**\n\n**I do not accept", 1))
    changed = [path for path, expected in moved.items() if body((ROOT / path).read_bytes()) != expected]
    originals["_archive/iwaxiv.md"] = archive
    changed.extend(path for path, expected in originals.items() if (ROOT / path).read_bytes() != expected)
    if changed:
        raise SystemExit("Unexpected Markdown changes in\n" + "\n".join(changed))

    # Only the new Projects page has no matching original body.
    projects = body((ROOT / "pages/07_works.md").read_bytes())
    targets = [line.split(b"](", 1)[1].split(b")", 1)[0]
               for line in projects.splitlines() if line.startswith(b"- [")]
    if len(set(targets)) != 5 or b"iwaxiv" in projects.lower():
        raise SystemExit("Expected five project links without IwaXiv")
    for target in targets:
        if b"](" + target + b")" not in home + others:
            raise SystemExit(f"Unexpected project link {target.decode()}")
    print(f"All {total} Markdown sources from {TAG} match byte for byte, including the archived section.")


if __name__ == "__main__":
    main()
