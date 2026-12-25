"""Derive concise English option maps. Patient rows never enter this export."""

import json
from pathlib import Path


def options(item):
    return {
        str(value): str(item["value_meaning"].get(str(value), {}).get("en", value))
        .replace("(R)", " (right)")
        .replace("(L)", " (left)")
        .strip()
        for value in item["possible-values"]
    }


def main():
    source = json.loads(Path("dataset/release_evidences.json").read_bytes())
    result = {}
    for key, item in source.items():
        if item["data_type"] != "B":
            values = options(item)
            if values == options(source["E_55"]) and key != "E_55":
                continue
            result[key] = values
    target = Path("backend/patients/choices.py")
    target.write_text(
        '"""English option labels adapted from DDXPlus (CC BY). See docs/DATASET_DOCUMENTATION.md."""\nOPTIONS = '
        + json.dumps(result, ensure_ascii=False, indent=4)
        + '\nfor key in ("E_57","E_133","E_152"):\n    OPTIONS[key]=OPTIONS["E_55"]\n',
        encoding="utf8",
    )


if __name__ == "__main__":
    main()
