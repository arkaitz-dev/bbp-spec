"""Build the candidate rank table and measure coverage and order stability.

usage: python3 analyze.py OUT_DIR
Reads OUT_DIR/{t1.txt,t1_cns_order.txt,hsrc.txt,words2.txt,zh_freq.json,yue_freq.json}.
Writes OUT_DIR/han-rank-v1.txt (the frozen table: T1 in frequency order),
OUT_DIR/table_candidate.txt (frozen table + automatic HK/Cantonese supplement,
which is NOT frozen and needs manual review) and OUT_DIR/report.json.
"""
import json
import sys
from collections import Counter

N23, N25 = 2697, 5695


def load_lines(path):
    with open(path, encoding="utf-8") as fh:
        return [l.rstrip("\n") for l in fh if l.strip()]


def load_freq(path):
    with open(path, encoding="utf-8") as fh:
        halves = json.load(fh)["halves"]
    chars = [Counter(h["chars"]) for h in halves]
    words = [Counter(h["words"]) for h in halves]
    stats = {"para_kept": sum(h["para_kept"] for h in halves),
             "para_rejected": sum(h["para_rejected"] for h in halves)}
    return chars, words, stats


def rank_by(freq, members):
    return sorted(members, key=lambda c: (-freq[c], ord(c)))


def char_coverage(order, freq, n):
    total = sum(freq.values())
    return sum(freq[c] for c in order[:n]) / total if total else 0.0


def word_coverage(order, words, n):
    rank = {c: i for i, c in enumerate(order)}
    total = sum(words.values())
    ok = sum(cnt for w, cnt in words.items()
             if rank.get(w[0], 1 << 30) < n and rank.get(w[1], 1 << 30) < n)
    return ok / total if total else 0.0


def type_coverage(order, vocab, n):
    prefix = set(order[:n])
    return sum(1 for w in vocab if w[0] in prefix and w[1] in prefix) / len(vocab)


def main():
    out = sys.argv[1]
    t1 = load_lines(f"{out}/t1.txt")
    t1_cns = load_lines(f"{out}/t1_cns_order.txt")
    hsrc = set(load_lines(f"{out}/hsrc.txt"))
    vocab = load_lines(f"{out}/words2.txt")
    zh_chars, zh_words, zh_stats = load_freq(f"{out}/zh_freq.json")
    yue_chars, yue_words, yue_stats = load_freq(f"{out}/yue_freq.json")
    zh_all, zh_w = zh_chars[0] + zh_chars[1], zh_words[0] + zh_words[1]
    yue_all, yue_w = yue_chars[0] + yue_chars[1], yue_words[0] + yue_words[1]

    t1set = set(t1)
    order = rank_by(zh_all, t1)
    supplement_pool = [c for c in rank_by(yue_all, hsrc - t1set) if yue_all[c] > 0]
    supplement = supplement_pool[:N25 - len(t1)]
    cuts = [N23, 4808, len(t1), N25]
    table = order + supplement
    with open(f"{out}/han-rank-v1.txt", "w", encoding="utf-8") as fh:
        fh.write("\n".join(order) + "\n")
    with open(f"{out}/table_candidate.txt", "w", encoding="utf-8") as fh:
        fh.write("\n".join(table) + "\n")

    rep = {"zh_stats": zh_stats, "yue_stats": yue_stats,
           "zh_han_tokens": sum(zh_all.values()), "yue_han_tokens": sum(yue_all.values()),
           "zh_word_tokens": sum(zh_w.values()), "t1_count": len(t1),
           "t1_zero_freq_in_zh": sum(1 for c in t1 if zh_all[c] == 0),
           "zh_han_token_share_outside_t1": 1 - sum(zh_all[c] for c in t1) / sum(zh_all.values()),
           "supplement": "".join(supplement),
           "top_zh_chars_outside_t1": [[c, zh_all[c]] for c in rank_by(zh_all, set(zh_all) - t1set)[:40]],
           "coverage": {}}

    # Out-of-sample: rank on half A, evaluate on half B, and vice versa.
    order_a, order_b = rank_by(zh_chars[0], t1), rank_by(zh_chars[1], t1)
    for n in cuts:
        rep["coverage"][n] = {
            "zh_char_tokens_freq_order": char_coverage(table, zh_all, n),
            "zh_2char_word_tokens_freq_order": word_coverage(table, zh_w, n),
            "zh_2char_word_tokens_out_of_sample_A_on_B": word_coverage(order_a + supplement, zh_words[1], n),
            "zh_2char_word_tokens_out_of_sample_B_on_A": word_coverage(order_b + supplement, zh_words[0], n),
            "zh_2char_word_tokens_cns_order": word_coverage(t1_cns + supplement, zh_w, n),
            "yue_2char_word_tokens_freq_order": word_coverage(table, yue_w, n),
            "cedict_2char_types_freq_order": type_coverage(table, vocab, n),
        }

    cut = N23
    pa, pb = set(order_a[:cut]), set(order_b[:cut])
    rep["stability_halves_prefix2697_symdiff"] = len(pa ^ pb)
    pyue = set(rank_by(yue_all, t1)[:cut])
    rep["stability_zh_vs_yue_prefix2697_symdiff"] = len(set(order[:cut]) ^ pyue)
    rep["cantonese_markers_rank"] = {c: (table.index(c) if c in table else None)
                                     for c in "嘅咗喺嘢哋啲冇睇佢唔"}
    with open(f"{out}/report.json", "w", encoding="utf-8") as fh:
        json.dump(rep, fh, ensure_ascii=False, indent=1)
    print(json.dumps(rep, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
