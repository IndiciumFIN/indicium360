"""Generate a complete live inventory without self-referential Git commits."""
import argparse
import json
import subprocess
from pathlib import Path

def position(root, ref, namespace=None):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(root), *args])
    root = Path(root).resolve()
    git_root = Path(git("rev-parse", "--show-toplevel").decode().strip()).resolve()
    if namespace is None:
        namespace = root.relative_to(git_root).as_posix()
        namespace = "" if namespace == "." else namespace
    prefix = namespace.rstrip("/") + "/" if namespace else ""
    commit = git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode().strip()
    entries = []
    for entry in git("ls-tree", "--full-tree", "-r", "-t", "-l", "-z", commit).split(b"\0"):
        if not entry:
            continue
        metadata, path = entry.split(b"\t", 1)
        mode, kind, sha, size = metadata.decode("ascii").split()
        path = path.decode("utf-8", errors="surrogateescape")
        if prefix and not path.startswith(prefix):
            continue
        entries.append(dict(path=path[len(prefix):], mode=mode, type=kind, sha=sha, bytes=None if size=="-" else int(size)))
    if len({e["path"] for e in entries}) != len(entries):
        raise ValueError("duplicate path")
    return dict(ref=ref, commit=commit, artifact_count=sum(e["type"]!="tree" for e in entries), directory_count=sum(e["type"]=="tree" for e in entries), entries=entries)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("refs", nargs="*", default=["HEAD"])
    args=parser.parse_args()
    root=Path(__file__).resolve().parents[2]
    print(json.dumps(dict(schema_version="1.0.0", positions=[position(root,r) for r in args.refs], certification="NOT_INFERRED"), ensure_ascii=True, indent=2))

if __name__=="__main__":
    main()
