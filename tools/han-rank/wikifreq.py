"""Count Han character frequencies and 2-char word occurrences in a MediaWiki XML dump read from stdin.

Only article pages (ns 0, non-redirect) are used, and only paragraphs that contain at least one
traditional-only character and no simplified-only character. Nothing is ever converted between
scripts. Pages are split into two halves by page ordinal parity so order stability can be measured.

usage: bzcat dump.xml.bz2 | python3 wikifreq.py UNIHAN_ZIP CEDICT_WORDS OUT_JSON
"""
import html
import json
import multiprocessing as mp
import re
import sys
from collections import Counter

import hanlib

HAN_RUN = None
TRAD = SIMP = WORDS = None

RE_COMMENT = re.compile(r"<!--.*?-->", re.S)
RE_REF = re.compile(r"<ref[^>/]*?>.*?</ref>|<ref[^>]*/>", re.S | re.I)
RE_TAG = re.compile(r"<[^>]+>")
RE_CONV = re.compile(r"-\{.*?\}-", re.S)
RE_TEMPLATE = re.compile(r"\{\{[^{}]*\}\}")
RE_MEDIA = re.compile(r"\[\[(?:File|Image|文件|檔案|档案|图像|圖像|Category|分类|分類):[^\]]*\]\]", re.I)
RE_LINK = re.compile(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]")
TABLE_PREFIXES = ("{|", "|", "!", "|}")


def init_worker(unihan_zip, words_path):
    global HAN_RUN, TRAD, SIMP, WORDS
    HAN_RUN = re.compile(hanlib.han_regex_class() + "+")
    TRAD, SIMP = hanlib.script_sets(unihan_zip)
    with open(words_path, encoding="utf-8") as fh:
        WORDS = {w.strip() for w in fh if w.strip()}


def clean(text):
    text = html.unescape(text)
    text = RE_COMMENT.sub("", text)
    text = RE_REF.sub("", text)
    text = RE_CONV.sub("", text)
    for _ in range(8):
        new = RE_TEMPLATE.sub("", text)
        if new == text:
            break
        text = new
    text = RE_MEDIA.sub("", text)
    text = RE_LINK.sub(r"\1", text)
    text = RE_TAG.sub("", text)
    return text


def process(batch):
    halves = [
        {"chars": Counter(), "words": Counter(), "para_kept": 0, "para_rejected": 0}
        for _ in range(2)
    ]
    for ordinal, raw in batch:
        h = halves[ordinal % 2]
        for line in clean(raw).split("\n"):
            line = line.strip()
            if not line or line.startswith(TABLE_PREFIXES):
                continue
            chars = set(line)
            if chars & SIMP or not chars & TRAD:
                h["para_rejected"] += 1
                continue
            h["para_kept"] += 1
            for run in HAN_RUN.findall(line):
                h["chars"].update(run)
                for i in range(len(run) - 1):
                    bg = run[i:i + 2]
                    if bg in WORDS:
                        h["words"][bg] += 1
    return halves


def pages(stream):
    """Yield (ordinal, wikitext) for ns-0 non-redirect pages, parsing the dump line by line."""
    ordinal = 0
    ns = None
    redirect = False
    buf = None
    for line in stream:
        if buf is not None:
            end = line.find("</text>")
            if end >= 0:
                buf.append(line[:end])
                if ns == "0" and not redirect:
                    yield ordinal, "".join(buf)
                    ordinal += 1
                buf = None
            else:
                buf.append(line)
            continue
        s = line.lstrip()
        if s.startswith("<page>"):
            ns, redirect = None, False
        elif s.startswith("<ns>"):
            ns = s[4:s.index("</ns>")]
        elif s.startswith("<redirect"):
            redirect = True
        elif s.startswith("<text"):
            start = s.index(">") + 1
            if s.endswith("/>\n") or s.rstrip().endswith("/>"):
                continue
            rest = s[start:]
            end = rest.find("</text>")
            if end >= 0:
                if ns == "0" and not redirect:
                    yield ordinal, rest[:end]
                    ordinal += 1
            else:
                buf = [rest]


def batches(it, size=200):
    batch = []
    for item in it:
        batch.append(item)
        if len(batch) == size:
            yield batch
            batch = []
    if batch:
        yield batch


def main():
    unihan_zip, words_path, out_path = sys.argv[1:4]
    stdin = open(sys.stdin.fileno(), encoding="utf-8", errors="replace", buffering=1 << 20)
    totals = [
        {"chars": Counter(), "words": Counter(), "para_kept": 0, "para_rejected": 0}
        for _ in range(2)
    ]
    n_pages = 0
    with mp.Pool(initializer=init_worker, initargs=(unihan_zip, words_path)) as pool:
        for result in pool.imap_unordered(process, batches(pages(stdin)), chunksize=4):
            for tot, part in zip(totals, result):
                tot["chars"].update(part["chars"])
                tot["words"].update(part["words"])
                tot["para_kept"] += part["para_kept"]
                tot["para_rejected"] += part["para_rejected"]
            n_pages += 1
            if n_pages % 500 == 0:
                print(f"batches={n_pages} kept={totals[0]['para_kept'] + totals[1]['para_kept']}",
                      file=sys.stderr, flush=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump({"halves": [{k: (dict(v) if isinstance(v, Counter) else v) for k, v in t.items()}
                              for t in totals]}, fh, ensure_ascii=False)
    print(f"done batches={n_pages}", file=sys.stderr)


if __name__ == "__main__":
    main()
