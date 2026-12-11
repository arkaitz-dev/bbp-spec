"""Extract (1) the T1 / H source sets from Unihan and (2) 2-char traditional CC-CEDICT headwords.

usage: python3 prep.py UNIHAN_ZIP CEDICT_ZIP OUT_DIR
Writes t1.txt, hsrc.txt (one char per line, code point order), words2.txt, prep_report.json.
"""
import json
import sys
import zipfile

import hanlib


def main():
    unihan_zip, cedict_zip, out_dir = sys.argv[1:4]
    u = hanlib.read_unihan(unihan_zip, ["kIRG_TSource", "kIRG_HSource", "kIICore"])

    t1 = sorted((c for c, v in u["kIRG_TSource"].items() if v.startswith("T1-")), key=ord)
    hsrc = sorted(u["kIRG_HSource"], key=ord)
    non_unified_t1 = [f"U+{ord(c):04X}" for c in t1 if not hanlib.is_han(c)]

    words = set()
    proper = 0
    with zipfile.ZipFile(cedict_zip) as z:
        name = next(n for n in z.namelist() if n.endswith(".u8") or n.endswith(".txt"))
        with z.open(name) as fh:
            for raw in fh:
                line = raw.decode("utf-8")
                if line.startswith("#"):
                    continue
                trad, _simp, rest = line.split(" ", 2)
                if len(trad) != 2 or not all(hanlib.is_han(c) for c in trad):
                    continue
                pinyin = rest[rest.index("[") + 1:rest.index("]")]
                if pinyin[:1].isupper():
                    proper += 1
                    continue
                words.add(trad)

    with open(f"{out_dir}/t1_cns_order.txt", "w", encoding="utf-8") as fh:
        fh.write("\n".join(sorted(t1, key=lambda c: u["kIRG_TSource"][c])) + "\n")
    for fname, seq in (("t1.txt", t1), ("hsrc.txt", hsrc), ("words2.txt", sorted(words))):
        with open(f"{out_dir}/{fname}", "w", encoding="utf-8") as fh:
            fh.write("\n".join(seq) + "\n")

    report = {
        "t1_count": len(t1),
        "t1_not_unified_ideograph": non_unified_t1,
        "t1_in_iicore": sum(1 for c in t1 if c in u["kIICore"]),
        "hsrc_count": len(hsrc),
        "cedict_2char_common_words": len(words),
        "cedict_2char_proper_names_excluded": proper,
    }
    with open(f"{out_dir}/prep_report.json", "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
