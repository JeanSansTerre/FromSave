"""Work out this build's version and write it to version.py (run by the build workflow).

- Release: the number asked for, or the next one after the last release.
- Test build: the last release plus the run number, such as "1.7.2 test 10". The app's update
  check places that after 1.7.2 and before 1.7.3, so test builds are still offered the next release.
"""
import os
import re
import subprocess
import sys

NOTES = "docs/RELEASE_NOTES.md"


def git(*args: str) -> str:
    return subprocess.run(("git", *args), capture_output=True, encoding="utf-8", check=True).stdout


def parse(version: str) -> tuple[int, ...]:
    return tuple(int(n) for n in version.split("."))


def main() -> None:
    released = {}
    for tag in git("tag").split():
        if re.fullmatch(r"v?\d+\.\d+\.\d+", tag):
            released[parse(tag.lstrip("v"))] = tag

    hand_made_tag = os.environ.get("RELEASE_TAG", "")
    if hand_made_tag:
        version = hand_made_tag.lstrip("vV")
    elif os.environ.get("PUBLISH") == "true":
        last = max(released)
        if os.environ["GITHUB_REF"] != "refs/heads/main":
            sys.exit("Releases are made from the main branch: choose main under Run workflow.")
        wanted = os.environ.get("WANTED", "").strip().lstrip("vV")
        version = wanted or f"{last[0]}.{last[1]}.{last[2] + 1}"
        if not re.fullmatch(r"\d+\.\d+\.\d+", version):
            sys.exit(f"The version must look like 1.8.0, not {version!r}.")
        if parse(version) <= last:
            sys.exit(f"Version {version} is not newer than {released[last]}, so the app would not offer it.")
        if not git("diff", "--name-only", released[last], "HEAD", "--", NOTES).strip():
            sys.exit(f"{NOTES} has not changed since {released[last]}: write what is new first.")
    else:
        last = max(released)
        version = "{}.{}.{} test {}".format(*last, os.environ["GITHUB_RUN_NUMBER"])
        commits = git("log", "--no-merges", "--format=- %s", f"{released[last]}..HEAD").splitlines()
        with open("test_notes.md", "w", encoding="utf-8") as f:
            f.write(f"Changes since {released[last]}, newest first:\n\n" + "\n".join(commits[:15]) + "\n")

    with open("version.py", "w", encoding="utf-8") as f:
        f.write(f'__version__ = "{version}"\n')
    with open(os.environ["GITHUB_ENV"], "a", encoding="utf-8") as f:
        f.write(f"VERSION={version}\n")
    print("Version", version)


if __name__ == "__main__":
    main()
