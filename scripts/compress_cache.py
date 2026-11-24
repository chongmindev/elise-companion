"""One-off: gzip every plain .json file under .cache/riot/ (about 10x smaller, no data lost).

Usage: uv run python scripts/compress_cache.py

The downloader now writes gzipped files itself; this converts what was saved before.
Safe to stop and re-run: each file is replaced atomically, one at a time.
"""

from elise import paths
from elise.ingest.riot import compress_file


def main() -> None:
    root = paths.cache_dir() / "riot"
    done = failed = 0
    for sub in ("matches", "timelines", "mastery", "match_ids", "ladder"):
        for path in (root / sub).rglob("*.json"):
            try:
                compress_file(path)
                done += 1
            except (OSError, ValueError) as e:
                failed += 1
                print(f"skipped {path.relative_to(root)}: {e}")
            if done % 2000 == 0 and done:
                print(f"{done} files compressed", flush=True)
    print(f"Done: {done} compressed, {failed} skipped")


if __name__ == "__main__":
    main()
