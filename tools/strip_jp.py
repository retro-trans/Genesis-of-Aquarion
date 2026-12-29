"""Write the English-only tables for version control from local build output."""
import json
import re
from aquarion import SOURCE, TRANSLATIONS, save


def main():
    for table in ("elf", "scenes"):
        source = json.loads((SOURCE / f"{table}.json").read_text(encoding="utf-8"))
        path = TRANSLATIONS / f"{table}.en.json"
        translations = json.loads(path.read_text(encoding="utf-8"))
        clean = []
        for row, target in zip(source, translations, strict=True):
            if (target["id"], target["sha256"]) != (row["id"], row["sha256"]):
                raise ValueError(f"Source mismatch for {row['id']}")
            if re.search(r"[\u3040-\u30ff\u3400-\u9fff\uff66-\uff9f]", target["en"]):
                raise ValueError(f"Japanese text in {row['id']}")
            clean.append({key: target[key] for key in ("id", "sha256", "en")})
        save(path, clean)
        print(path, len(clean), "English records")


if __name__ == "__main__":
    main()
