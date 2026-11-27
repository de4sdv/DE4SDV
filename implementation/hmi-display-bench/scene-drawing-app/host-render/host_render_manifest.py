"""Write one manifest JSON per rendered PNG and an index.json, from the facts of one render run.

The render tests write, beside each PNG, a render record `<caseId>.render.json` (case id, image, scene area and its
rectangle in the PNG, caption lines, input file, scene id, look and palette, SDK level, graphics mode, render
time). This tool
adds what only the run knows: the code commit and whether the tree was clean, the SHA-256 of the image and of the
input file's bytes at that commit, the tool versions read from the tools' own output, and the host. It refuses a dirty
tree unless --allow-dirty names why. Standard library only.

An input that a render record names by an absolute path outside the repository (the case set scene-file) is for
previews only: its SHA-256 is that of its bytes, and its manifest and index entry say inputCommitted false, name its
producer (--input-producer, required for such an input) and carry the preview note.

    python host_render_manifest.py --repo <worktree> --commit <40 hex> --render-dir <dir> --tools-json <json>
        --java-version <file> --gradle-version <file> --os-release <file> --kernel <text> --host <name>
        --size-source <text> [--allow-dirty <why>] [--input-producer <text>]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path


def parse_java_version(text: str) -> dict[str, str]:
    """The version and runtime lines of `java -version` (its stderr)."""
    version = re.search(r'^\S+ version "([^"]+)"', text, re.M)
    runtime = re.search(r"^(.*Runtime Environment.*)$", text, re.M)
    if not version or not runtime:
        raise ValueError(f"not the output of java -version: {text[:200]!r}")
    return {"version": version.group(1), "runtime": runtime.group(1).strip()}


def parse_gradle_version(text: str) -> str:
    """The version of the `Gradle <version>` line of `gradle --version`."""
    match = re.search(r"^Gradle (\S+)\s*$", text, re.M)
    if not match:
        raise ValueError(f"not the output of gradle --version: {text[:200]!r}")
    return match.group(1)


def parse_os_release(text: str) -> str:
    match = re.search(r'^PRETTY_NAME="?([^"\n]+)"?\s*$', text, re.M)
    if not match:
        raise ValueError("no PRETTY_NAME in os-release")
    return match.group(1)


PREVIEW_NOTE = "an input outside the repository: for previews only, never a render of record"


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _git(repo: Path, *args: str) -> bytes:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True).stdout


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    for name in ("--repo", "--commit", "--render-dir", "--tools-json", "--java-version", "--gradle-version",
                 "--os-release", "--kernel", "--host", "--size-source"):
        parser.add_argument(name, required=True)
    parser.add_argument("--allow-dirty", default=None, help="write manifests for a dirty tree; says why")
    parser.add_argument("--input-producer", default=None,
                        help="what made an input outside the repository; required for such an input")
    args = parser.parse_args(argv)
    repo, out = Path(args.repo), Path(args.render_dir)
    records = [(path, json.loads(path.read_text())) for path in sorted(out.glob("*.render.json"))]
    top = Path(_git(repo, "rev-parse", "--show-toplevel").decode().strip()).resolve()
    for path, record in records:
        input_file = record["inputFile"]
        if input_file and Path(input_file).is_absolute():
            if Path(input_file).resolve().is_relative_to(top):
                print(f"ERROR: {path.name}: the input {input_file} is an absolute path inside the repository; "
                      f"name a committed input by its repo path", file=sys.stderr)
                return 2
            if not args.input_producer:
                print(f"ERROR: {path.name}: the input {input_file} lies outside the repository; "
                      f"--input-producer must name what made it", file=sys.stderr)
                return 2

    head = _git(repo, "rev-parse", "HEAD").decode().strip()
    if args.commit != head:
        print(f"ERROR: --commit {args.commit} is not the checked-out HEAD {head}", file=sys.stderr)
        return 2
    porcelain = _git(repo, "status", "--porcelain", "--untracked-files=all").decode()
    tree_clean = porcelain == ""
    if not tree_clean and not args.allow_dirty:
        print(f"ERROR: the tree is not clean; refusing to write manifests (--allow-dirty <why>):\n{porcelain}",
              file=sys.stderr)
        return 2

    tools_json = json.loads(Path(args.tools_json).read_text())
    artifact = tools_json["androidRuntimeArtifact"]
    tools = {
        "jdk": parse_java_version(Path(args.java_version).read_text()),
        "gradle": parse_gradle_version(Path(args.gradle_version).read_text()),
        "robolectric": tools_json["robolectric"],
        "androidRuntimeArtifact": {"coordinates": artifact["coordinates"],
                                   "sha256": _sha256(Path(artifact["file"]).read_bytes())},
        "os": parse_os_release(Path(args.os_release).read_text()),
        "kernel": args.kernel.strip(),
    }

    entries = []
    for record_path, record in records:
        image = out / record["image"]
        input_file = record["inputFile"]
        outside = bool(input_file) and Path(input_file).is_absolute()
        if outside:
            input_sha = _sha256(Path(input_file).read_bytes())
        else:
            input_sha = _sha256(_git(repo, "show", f"{args.commit}:{input_file}")) if input_file else None
        manifest = {
            "image": record["image"],
            "imageSha256": _sha256(image.read_bytes()),
            "caseId": record["caseId"],
            "codeCommit": args.commit,
            "treeClean": tree_clean,
            "inputFile": input_file,
            "inputFileSha256": input_sha,
            "sceneId": record["sceneId"],
            "sceneLook": record["sceneLook"],
            "scenePalette": record.get("scenePalette"),
            "sceneArea": {**record["sceneArea"], "sizeSource": args.size_source},
            "caption": record["caption"],
            "tools": {**tools, "sdkLevel": record["sdkLevel"], "graphicsMode": record["graphicsMode"]},
            "renderedAtUtc": record["renderedAtUtc"],
            "host": args.host,
        }
        if not tree_clean:
            manifest["dirtyReason"] = args.allow_dirty
        outside_fields = {}
        if outside:
            outside_fields = {"inputFile": input_file, "inputFileSha256": input_sha, "inputCommitted": False,
                              "inputProducer": args.input_producer, "inputNote": PREVIEW_NOTE}
            manifest.update(outside_fields)
        name = f"{record['caseId']}.manifest.json"
        (out / name).write_text(json.dumps(manifest, indent=2) + "\n")
        entries.append({"caseId": record["caseId"], "image": record["image"],
                        "imageSha256": manifest["imageSha256"], "manifest": name, **outside_fields})
    index = {"codeCommit": args.commit, "treeClean": tree_clean, "images": entries}
    (out / "index.json").write_text(json.dumps(index, indent=2) + "\n")
    print(f"MANIFESTS {len(entries)} {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
