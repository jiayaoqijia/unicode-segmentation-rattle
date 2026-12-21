# Copyright 2026 The unicode-segmentation-rattle Authors
# SPDX-License-Identifier: GPL-3.0-only

"""Makes the data of the definition, and the tables of the code, from the files of the Unicode Character Database.

    python3 -I tools/generate.py FOLDER            writes the four kinds of file that are named below
    python3 -I tools/generate.py FOLDER --compare  writes nothing, and says whether they are what it would write

FOLDER has these files of the version that README.md names, from https://www.unicode.org/Public/18.0.0/ucd/ :
GraphemeBreakProperty.txt, WordBreakProperty.txt, SentenceBreakProperty.txt (in auxiliary/), emoji-data.txt (in emoji/),
DerivedCoreProperties.txt, and DerivedGeneralCategory.txt (in extracted/).

It writes
  unicode_segmentation/specs/Data/*.antt      the values and ranges of each property, which the definition rests on
  unicode_segmentation/specs/Machines/*.antt  what each state and each kind of character of a machine stands for
  unicode_segmentation/src/tables.rt          the tables that the code reads

The proof checker compares the last two with the first and with the rules, so nothing rests on this program but the
data itself: that specs/Data has what Unicode's files say.
"""

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent / "unicode_segmentation"
# The characters that the tables have. All others have no value of any property.
COVERED = [(0, 0x40000), (0xE0000, 0xE1000)]
BLOCK = 64
WIDTH = 120

GRAPHEME = ["Other", "CR", "LF", "Control", "Extend", "ZWJ", "Regional_Indicator", "Prepend", "SpacingMark",
            "L", "V", "T", "LV", "LVT"]
CONJUNCT = ["None", "Linker", "Consonant", "Extend"]
WORD = ["Other", "CR", "LF", "Newline", "Extend", "ZWJ", "Format", "Regional_Indicator", "Katakana", "Hebrew_Letter",
        "ALetter", "Single_Quote", "Double_Quote", "MidNumLet", "MidLetter", "MidNum", "Numeric", "ExtendNumLet",
        "WSegSpace"]
SENTENCE = ["Other", "CR", "LF", "Sep", "Extend", "Format", "Sp", "Lower", "Upper", "OLetter", "Numeric", "ATerm",
            "SContinue", "STerm", "Close"]

# ---- Unicode's files


def ranges(path, pick):
    """The ranges of a file as (first, last, value), in order, joined where they touch. `pick` takes a line's fields."""
    found = []
    for line in path.read_text(encoding="utf-8").splitlines():
        fields = [field.strip() for field in line.split("#")[0].split(";")]
        if len(fields) < 2 or pick(fields[1:]) is None:
            continue
        ends = fields[0].split("..")
        found.append((int(ends[0], 16), int(ends[-1], 16), pick(fields[1:])))
    if not found:
        sys.exit(f"{path} has no line for a property")
    joined = []
    for first, last, value in sorted(found):
        if joined and first <= joined[-1][1]:
            sys.exit(f"{path} has U+{first:04X} twice")
        if joined and first == joined[-1][1] + 1 and value == joined[-1][2]:
            joined[-1] = (joined[-1][0], last, value)
        else:
            joined.append((first, last, value))
    return joined


def read(folder):
    def one(name):
        return lambda fields: 1 if fields[0] == name else None

    def of(names):
        return lambda fields: names.index(fields[0])

    core = folder / "DerivedCoreProperties.txt"
    return {
        "grapheme": ranges(folder / "GraphemeBreakProperty.txt", of(GRAPHEME)),
        "conjunct": ranges(core, lambda f: CONJUNCT.index(f[1]) if f[0] == "InCB" else None),
        "pictographic": ranges(folder / "emoji-data.txt", one("Extended_Pictographic")),
        "word": ranges(folder / "WordBreakProperty.txt", of(WORD)),
        "sentence": ranges(folder / "SentenceBreakProperty.txt", of(SENTENCE)),
        "alphabetic": ranges(core, one("Alphabetic")),
        "number": ranges(folder / "DerivedGeneralCategory.txt", lambda f: 1 if f[0] in ("Nd", "Nl", "No") else None),
    }


def spread(found):
    """The value of every character."""
    values = [0] * 0x110000
    for first, last, value in found:
        values[first:last + 1] = [value] * (last + 1 - first)
    return values


# ---- The machines. A state is what the rules can still ask about the text before a place. The names of these questions
# ---- are those of the records in specs/Machines, in the same order.


def grapheme_next(kind, seen):
    g, conjunct, pictographic = GRAPHEME[kind[0]], CONJUNCT[kind[1]], kind[2]
    (_, _, _, _, _, _, _, linked, picture, joiner, odd) = seen
    return (1, g == "CR", g in ("Control", "CR", "LF"), g == "L", g in ("LV", "V"), g in ("LVT", "T"), g == "Prepend",
            linked if conjunct == "Extend" else conjunct == "Linker", picture if g == "Extend" else pictographic,
            g == "ZWJ" and picture, g == "Regional_Indicator" and not odd)


def grapheme_verdict(kind, seen):
    """0: no break, 1: a break, 2: a break only between legacy clusters."""
    g, conjunct, pictographic = GRAPHEME[kind[0]], CONJUNCT[kind[1]], kind[2]
    (some, cr, control, l, v, t, prepend, linked, _, joiner, odd) = seen
    if not some:
        return 1
    if cr and g == "LF":
        return 0
    if control or g in ("Control", "CR", "LF"):
        return 1
    if l and g in ("L", "V", "LV", "LVT") or v and g in ("V", "T") or t and g == "T" or g in ("Extend", "ZWJ"):
        return 0
    if joiner and pictographic or odd and g == "Regional_Indicator":
        return 0
    return 2 if g == "SpacingMark" or prepend or linked and conjunct == "Consonant" else 1


def word_next(kind, seen):
    w = WORD[kind[0]]
    (some, _, newline, _, _, letter, hebrew, numeric, katakana, extender, mid_letter, quoted, mid_number, odd) = seen
    near = (1, w == "CR", w in ("Newline", "CR", "LF"), w == "ZWJ", w == "WSegSpace")
    if w in ("Extend", "Format", "ZWJ") and some and not newline:
        return near + seen[5:]
    return near + (w in ("ALetter", "Hebrew_Letter"), w == "Hebrew_Letter", w == "Numeric", w == "Katakana",
                   w == "ExtendNumLet", w in ("MidLetter", "MidNumLet", "Single_Quote") and letter,
                   w == "Double_Quote" and hebrew, w in ("MidNum", "MidNumLet", "Single_Quote") and numeric,
                   w == "Regional_Indicator" and not odd)


def word_verdict(kind, seen):
    """0: no break, 1: a break, 2 to 4: a break unless a letter, a Hebrew letter or a number comes next."""
    w, pictographic = WORD[kind[0]], kind[1]
    (some, cr, newline, zwj, space, letter, hebrew, numeric, katakana, extender, mid_letter, quoted, mid_number,
     odd) = seen
    is_letter, is_hebrew, is_numeric = w in ("ALetter", "Hebrew_Letter"), w == "Hebrew_Letter", w == "Numeric"
    if not some:
        return 1
    if cr and w == "LF":
        return 0
    if newline or w in ("Newline", "CR", "LF"):
        return 1
    if zwj and pictographic or space and w == "WSegSpace" or w in ("Extend", "Format", "ZWJ"):
        return 0
    if (letter or mid_letter) and is_letter or hebrew and w == "Single_Quote" or quoted and is_hebrew:
        return 0
    if (numeric or letter or mid_number) and is_numeric or numeric and is_letter or katakana and w == "Katakana":
        return 0
    if (letter or numeric or katakana or extender) and w == "ExtendNumLet":
        return 0
    if extender and (is_letter or is_numeric or w == "Katakana") or odd and w == "Regional_Indicator":
        return 0
    if letter and w in ("MidLetter", "MidNumLet", "Single_Quote"):
        return 2
    if hebrew and w == "Double_Quote":
        return 3
    return 4 if numeric and w in ("MidNum", "MidNumLet", "Single_Quote") else 1


def sentence_next(kind, seen):
    s = SENTENCE[kind[0]]
    (some, _, separator, _, cased, _, closed, spaced, full_closed, full_spaced) = seen
    near = (1, s == "CR", s in ("Sep", "CR", "LF"))
    if s in ("Extend", "Format") and some and not separator:
        return near + seen[3:]
    closes = closed if s == "Close" else s in ("ATerm", "STerm")
    full = full_closed if s == "Close" else s == "ATerm"
    return near + (s == "ATerm", s in ("Upper", "Lower"), s == "ATerm" and cased, closes,
                   spaced if s == "Sp" else closes, full, full_spaced if s == "Sp" else full)


def sentence_verdict(kind, seen):
    """0: no break, 1: a break, 2: a break unless a lowercase letter follows, as rule SB8 says."""
    s = SENTENCE[kind[0]]
    (some, cr, separator, full_stop, _, cased_stop, closed, spaced, _, full_spaced) = seen
    if not some:
        return 1
    if cr and s == "LF":
        return 0
    if separator:
        return 1
    if s in ("Extend", "Format") or full_stop and s == "Numeric" or cased_stop and s == "Upper":
        return 0
    if spaced and s in ("SContinue", "ATerm", "STerm", "Sp", "Sep", "CR", "LF") or closed and s == "Close":
        return 0
    if full_spaced and s not in ("OLetter", "Upper"):
        return 0 if s == "Lower" else 2
    return 1 if spaced else 0


def machine(kinds, following, verdict, size):
    """All states that a text can lead to, and for each state and kind the verdict and the next state in one number."""
    states, steps = [(0,) * size], []
    for seen in states:
        for kind in kinds:
            after = tuple(int(bool(it)) for it in following(kind, seen))
            if after not in states:
                states.append(after)
            steps.append(verdict(kind, seen) * 32 + states.index(after))
        steps += [0] * (32 - len(kinds))
    return states, steps + [0] * (1024 - len(steps))


def from_the_back(kinds, steps, count):
    """What a machine's steps say when the characters before are not known.

    settled: the state after a kind of character, if that is the same whatever came before, or else 255.
    pairs: the verdict between two kinds, if that is the same whatever came before, or else 7.
    """
    def one(items, otherwise):
        return items.pop() if len(items) == 1 else otherwise

    after = [{steps[state * 32 + kind] % 32 for state in range(count)} for kind in range(len(kinds))]
    settled = [one(set(states), 255) for states in after] + [255] * (32 - len(kinds))
    pairs = []
    for states in after:
        pairs += [one({steps[state * 32 + kind] // 32 for state in states}, 7) for kind in range(len(kinds))]
        pairs += [7] * (32 - len(kinds))
    return settled, pairs + [7] * (1024 - len(pairs))


def pack(rows):
    """The number of each block of 64 characters, the blocks, and the rows of the blocks that have just one.

    Blocks 0 and 1 are ASCII. Those with the same row throughout are next, the first all zeros, and then all others.
    """
    found = [rows[start:start + BLOCK] for first, end in COVERED for start in range(first, end, BLOCK)]
    if sum(row != 0 for row in rows) != sum(row != 0 for block in found for row in block):
        sys.exit("a character that the tables leave out has a value")
    even = [0] + sorted({block[0] for block in found if len(set(block)) == 1} - {0})
    blocks = [found[0], found[1]] + [[row] * BLOCK for row in even]
    number = {tuple(block): i for i, block in enumerate(blocks)}
    index = []
    for block in found:
        if tuple(block) not in number:
            number[tuple(block)] = len(blocks)
            blocks.append(block)
        index.append(number[tuple(block)])
    return index, [row for block in blocks for row in block], even


# ---- Writing


def lines(items, indent="    "):
    out, line = [], indent[:-1]
    for i, item in enumerate(items):
        item = " " + item + ("," if i + 1 < len(items) else "")
        if len(line + item) > WIDTH:
            out.append(line)
            line = indent[:-1]
        line += item
    return "\n".join(out + [line])


HEAD = """{c} Copyright 2026 The unicode-segmentation-rattle Authors
{c} SPDX-License-Identifier: GPL-3.0-only{data}

"""


def antt_values(names, prefix=""):
    return "\n".join(f"abbrev pub {prefix}{name} : ℕ\n{prefix}{name} = {i}" for i, name in enumerate(names) if i)


def antt_ranges(name, title, found, names=None, prefix=""):
    if names:
        body = lines([f"(0x{a:04X}, 0x{b:04X}, {prefix}{names[v]})" for a, b, v in found])
    else:
        body = lines([f"(0x{a:04X}, 0x{b:04X}, 1)" for a, b, v in found])
    return f"-- {title}\nunfoldable pub {name} : List (ℕ × ℕ × ℕ)\n{name} = [\n{body}\n  ]\n"


def antt_list(name, items, note=None):
    note = f"-- {note}\n" if note else ""
    return f"{note}abbrev pub {name} : List ℕ\n{name} = [\n{lines([str(it) for it in items])}\n  ]\n"


def eights(rows):
    """Eight rows in each number, the first in its lowest byte. A proof can't see a table of more than 10,000 numbers."""
    return [sum(row << 8 * i for i, row in enumerate(rows[at:at + 8])) for at in range(0, len(rows), 8)]


def rattle_table(name, kind, items):
    return f"pub(crate) static {name}: [{kind}; {len(items)}] = [\n{lines([str(it) for it in items])}\n];\n"


IMPORTS = "from Prim.Native.Nat use ℕ\nfrom std.List use List, [], ◌∷◌\n\n"


def make(folder):
    data = read(folder)
    values = {name: spread(found) for name, found in data.items()}
    unicode_data = HEAD.format(c="--", data=" AND Unicode-3.0") + "-- Of Unicode 18.0.0, by `tools/generate.py`. "
    plain = HEAD.format(c="--", data="") + "-- By `tools/generate.py`. "
    code = HEAD.format(c="//", data=" AND Unicode-3.0")
    code += "//! The tables for Unicode 18.0.0, by `tools/generate.py`. The proof checker compares them with the "
    code += "definition.\n\n/// The version of Unicode whose data this is.\n"
    code += "pub const UNICODE_VERSION: (u64, u64, u64) = (18, 0, 0);\n"
    out = {}

    out["specs/Data/Graphemes.antt"] = (
        unicode_data + "The properties that the rules for grapheme clusters go by.\n\n" + IMPORTS
        + "-- The values of Grapheme_Cluster_Break. A character in no range has 0, which is Other.\n"
        + antt_values(GRAPHEME) + "\n\n"
        + antt_ranges("grapheme_ranges", "GraphemeBreakProperty.txt", data["grapheme"], GRAPHEME)
        + "\n-- The values of Indic_Conjunct_Break, InCB for short. A character in no range has 0, which is None.\n"
        + antt_values(CONJUNCT, "InCB_") + "\n\n"
        + antt_ranges("conjunct_ranges", "InCB in DerivedCoreProperties.txt", data["conjunct"], CONJUNCT, "InCB_"))
    out["specs/Data/Words.antt"] = (
        unicode_data + "The property that the rules for words go by.\n\n" + IMPORTS
        + "-- The values of Word_Break. A character in no range has 0, which is Other.\n"
        + antt_values(WORD) + "\n\n" + antt_ranges("word_ranges", "WordBreakProperty.txt", data["word"], WORD))
    out["specs/Data/Sentences.antt"] = (
        unicode_data + "The property that the rules for sentences go by.\n\n" + IMPORTS
        + "-- The values of Sentence_Break. A character in no range has 0, which is Other.\n"
        + antt_values(SENTENCE) + "\n\n"
        + antt_ranges("sentence_ranges", "SentenceBreakProperty.txt", data["sentence"], SENTENCE))
    out["specs/Data/Characters.antt"] = (
        unicode_data + "Properties that a character has or hasn't. Those in a range have them.\n\n" + IMPORTS
        + antt_ranges("pictographic_ranges", "Extended_Pictographic in emoji-data.txt", data["pictographic"]) + "\n"
        + antt_ranges("alphabetic_ranges", "Alphabetic in DerivedCoreProperties.txt", data["alphabetic"]) + "\n"
        + antt_ranges("number_ranges", "Nd, Nl and No in DerivedGeneralCategory.txt", data["number"]))

    def add(name, title, columns, following, verdict, size, extra):
        kinds = sorted(set(zip(*(values[column] for column in columns))))
        number = {kind: i for i, kind in enumerate(kinds)}
        rows = [number[kind] for kind in zip(*(values[column] for column in columns))]
        for weight, column in extra:
            rows = [row + weight * bit for row, bit in zip(rows, values[column])]
        index, table, even = pack(rows)
        states, steps = machine(kinds, following, verdict, size)
        settled, pairs = from_the_back(kinds, steps, len(states))
        if len(kinds) > 32 or len(states) > 32 or kinds[0] != (0,) * len(columns):
            sys.exit(f"the machine for {name} is too large")
        nonlocal code
        big = name.upper()
        code += f"\n// ---- {title}\n\n/// The block of each {BLOCK} characters.\n"
        code += rattle_table(f"{big}_INDEX", "u16", index)
        code += "\n/// The kind of each character in a block" + (", and flags" if extra else "") + ". Each number has eight.\n"
        code += rattle_table(f"{big}_ROWS", "u64", eights(table))
        code += "\n/// For 32 kinds in each state: the next state, and the verdict times 32.\n"
        code += rattle_table(f"{big}_STEPS", "u8", steps)
        if name != "sentence":
            code += "\n/// The state after a kind of character, if it is the same whatever came before.\n"
            code += rattle_table(f"{big}_SETTLED", "u8", settled)
            code += "\n/// For 32 kinds after each kind: the verdict between the two, if it is always the same.\n"
            code += rattle_table(f"{big}_PAIRS", "u8", pairs)
        text = plain + "What the kinds of characters and the states of the code's machine stand for.\n\n" + IMPORTS
        text += f"abbrev pub blocks : ℕ\nblocks = {len(table) // BLOCK}\n\n"
        text += f"abbrev pub kinds : ℕ\nkinds = {len(kinds)}\n\nabbrev pub states : ℕ\nstates = {len(states)}\n\n"
        for i, column in enumerate(columns):
            text += antt_list(f"{column}_of", [kind[i] for kind in kinds], f"The {column} value of each kind") + "\n"
        text += antt_list("even_rows", even, "The rows of blocks 2 and on that have the same row throughout") + "\n"
        text += antt_list("views", [sum(bit << i for i, bit in enumerate(seen)) for seen in states],
                          "What each state says of the text before, one bit for each field of `Seen`")
        out[f"specs/Machines/{name.capitalize()}s/Data.antt"] = text

    add("grapheme", "Grapheme clusters", ["grapheme", "conjunct", "pictographic"], grapheme_next, grapheme_verdict, 11, [])
    marks = [(32, "alphabetic"), (64, "number")]
    add("word", "Words", ["word", "pictographic"], word_next, word_verdict, 14, marks)
    add("sentence", "Sentences", ["sentence"], sentence_next, sentence_verdict, 10, marks)
    out["src/tables.rt"] = code
    return out


def main():
    if len(sys.argv) not in (2, 3) or sys.argv[2:] not in ([], ["--compare"]):
        sys.exit(__doc__)
    differ = 0
    for name, text in make(pathlib.Path(sys.argv[1])).items():
        path = ROOT / name
        if len(sys.argv) == 2:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            print("wrote", name)
        else:
            same = path.is_file() and path.read_text(encoding="utf-8") == text
            differ += not same
            print("same     " if same else "different", name)
    sys.exit(differ != 0)


main()
