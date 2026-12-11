"""Shared helpers: Unihan parsing and the frozen Unified_Ideograph ranges (Unicode 18.0 PropList)."""
import zipfile

UNIFIED_IDEOGRAPH_RANGES = [
    (0x3400, 0x4DBF), (0x4E00, 0x9FFF),
    (0xFA0E, 0xFA0F), (0xFA11, 0xFA11), (0xFA13, 0xFA14), (0xFA1F, 0xFA1F),
    (0xFA21, 0xFA21), (0xFA23, 0xFA24), (0xFA27, 0xFA29),
    (0x20000, 0x2A6DF), (0x2A700, 0x2B81E), (0x2B820, 0x2CEAD),
    (0x2CEB0, 0x2EBE0), (0x2EBF0, 0x2EE5D), (0x30000, 0x3134A),
    (0x31350, 0x33479),
]


def is_han(ch):
    cp = ord(ch)
    for lo, hi in UNIFIED_IDEOGRAPH_RANGES:
        if lo <= cp <= hi:
            return True
    return cp == 0x3007


def han_regex_class():
    parts = [f"\\U{lo:08X}-\\U{hi:08X}" for lo, hi in UNIFIED_IDEOGRAPH_RANGES]
    return "[" + "".join(parts) + "〇]"


def read_unihan(zip_path, wanted_fields):
    """Return {field: {char: value}} for the requested Unihan fields."""
    out = {f: {} for f in wanted_fields}
    with zipfile.ZipFile(zip_path) as z:
        for name in z.namelist():
            if not name.endswith(".txt"):
                continue
            with z.open(name) as fh:
                for raw in fh:
                    line = raw.decode("utf-8")
                    if not line.startswith("U+"):
                        continue
                    cp, field, value = line.rstrip("\n").split("\t", 2)
                    if field in out:
                        out[field][chr(int(cp[2:], 16))] = value
    return out


def variant_targets(value):
    """Unihan variant values look like 'U+53D1' or 'U+767C<kLau U+9AEE'."""
    return {chr(int(tok.split("<")[0][2:], 16)) for tok in value.split() if tok.startswith("U+")}


def script_sets(unihan_zip):
    """Characters usable as script evidence.

    trad_only: has a simplified variant different from itself and is not its own simplified form.
    simp_only: has a traditional variant different from itself and is not its own traditional form.
    Unihan variant fields are provisional; they are used only as a corpus filter, never as a mapping.
    """
    v = read_unihan(unihan_zip, ["kSimplifiedVariant", "kTraditionalVariant"])
    trad_only = {c for c, val in v["kSimplifiedVariant"].items() if c not in variant_targets(val)}
    simp_only = {c for c, val in v["kTraditionalVariant"].items() if c not in variant_targets(val)}
    overlap = trad_only & simp_only
    return trad_only - overlap, simp_only - overlap
