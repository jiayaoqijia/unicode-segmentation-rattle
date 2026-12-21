<p align="center">
  <img src="docs/logo.svg" width="112" alt="" />
</p>

<h1 align="center">unicode-segmentation-rattle</h1>

<p align="center">
  <strong>Grapheme clusters, words and sentences, proved to be cut where Unicode says</strong>
  <br />
  The Rust crate <a href="https://github.com/unicode-rs/unicode-segmentation"><code>unicode-segmentation</code></a>, rewritten in <a href="https://github.com/anthropics/rattle">Rattle</a>
</p>

<p align="center">
  <a href="#formal-verification"><img src="https://img.shields.io/badge/proofs-machine--checked-brightgreen" alt="proofs: machine-checked" /></a>
  <img src="https://img.shields.io/badge/unsafe-none-brightgreen" alt="unsafe: none" />
  <img src="https://img.shields.io/badge/axioms-none-brightgreen" alt="axioms: none" />
  <a href="#tests"><img src="https://img.shields.io/badge/tested%20against%20the%20crate%201.14.0-733%2C341%20texts-blue" alt="tested against the crate 1.14.0: 733,341 texts" /></a>
  <a href="#security"><img src="https://img.shields.io/badge/status-research%2C%20unaudited-orange" alt="status: research, unaudited" /></a>
</p>

<p align="center">
  <a href="https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56"><img src="https://img.shields.io/badge/Rattle-3237c1496-blue?logo=anthropic&amp;logoColor=white" alt="Rattle: 3237c1496" /></a>
  <a href="https://www.unicode.org/reports/tr29/tr29-49.html"><img src="https://img.shields.io/badge/Unicode-18.0.0-5455fe?logo=unicode&amp;logoColor=white" alt="Unicode: 18.0.0" /></a>
  <img src="https://img.shields.io/badge/platform-x86--64%20Linux-555555?logo=linux&amp;logoColor=white" alt="platform: x86-64 Linux" />
  <a href="#use-it-with-an-ai-model"><img src="https://img.shields.io/badge/AI%20skill-included-d97757?logo=claude&amp;logoColor=white" alt="AI skill: included" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0-a42e2b?logo=gnu&amp;logoColor=white" alt="license: GPL-3.0" /></a>
</p>

<p align="center">
  <a href="#quickstart">Quickstart</a> &middot;
  <a href="#formal-verification">Formal verification</a> &middot;
  <a href="#what-it-took">What it took</a> &middot;
  <a href="#design">Design</a> &middot;
  <a href="#api">API</a> &middot;
  <a href="#tests">Tests</a> &middot;
  <a href="#benchmarks">Benchmarks</a> &middot;
  <a href="#use-it-with-an-ai-model">AI skill</a> &middot;
  <a href="#faq">FAQ</a>
</p>

---

> [!WARNING]
> **This is a research project, and it isn't ready for production.** Rattle is itself a research preview, and
> nobody has audited this code for security. The interface may change without notice.

> [!IMPORTANT]
> **Tested, but not proved:** what `size_hint` says of an iterator, and that the ranges of characters in
> [`specs/Data`](unicode_segmentation/specs/Data) are those of Unicode's files. A program made them, and the tests
> compare every character with the Rust crate.
> **Missing:** `GraphemeCursor` needs the whole text in each call. It can't work on a text in parts, so there is no
> `provide_context`. [More](#what-is-missing).

What a reader sees as one character can be many code points: a letter with its accents, a flag, a family of emoji.
[Unicode Standard Annex 29](https://www.unicode.org/reports/tr29/tr29-49.html) has the rules for where such a cluster
ends, and where words and sentences do. Text editors, terminals and search engines follow them. Each rule looks at the
text on both sides of a place, some of them arbitrarily far.

Here the rules are written down one by one, as the annex has them, and it is proved that the code cuts every text
exactly where they say. That holds for extended and legacy clusters, words and sentences, and for clusters and words
also from the back.

```rust
use unicode_segmentation::{GraphemeCursor, UnicodeSegmentation};

let text = "Mr. Fox can't jump 3.5 feet. \u{1F44B}\u{1F3FD}!";
let mut words: Vec<&str> = Vec::new();
for word in text.unicode_words() {
    words.push(word);
}
assert!(words.as_slice() == ["Mr", "Fox", "can't", "jump", "3.5", "feet"]);

// A thumb with a skin tone and a flag are two characters each, and one cluster each.
let text = "a\u{1F44D}\u{1F3FD}\u{1F1EF}\u{1F1F5}";
assert!(text.chars().count() == 5 && text.graphemes(true).count() == 3);
assert!(text.grapheme_indices(true).next_back() == Some((9, "\u{1F1EF}\u{1F1F5}")));

let mut cursor = GraphemeCursor::new(0, text.len(), true);
assert!(cursor.next_boundary(text, 0) == Ok(Some(1)));
assert!(cursor.next_boundary(text, 0) == Ok(Some(9)));
```

| Claim | Basis |
|:--|:--|
| Clusters (extended and legacy), words and sentences are cut exactly where the rules of UAX #29 say | **Proved**, for every text |
| Clusters and words from the back are those from the front | **Proved**, for every text |
| The pieces joined are the text, each piece is whole characters, and nothing panics | **Proved**, for every text |
| Unicode's own 3,309 tests pass, and the Rust crate gives the same for 733,341 texts, but for words from the back in 2 of them | **Tested** |
| 1.5 to 7 times as fast as the Rust crate in most cases. Up to 1.4 times as slow for clusters and `unicode_words` of plain ASCII, and far slower from the back for a long run of flags | **Measured**, on one machine |
| Time and memory | **No claim.** Some calls take [time that grows with the square](#how-long-a-call-takes) of a run's length |

### Related work

[johnpyp/rattle-libs](https://github.com/johnpyp/rattle-libs/tree/e5e4f1ad5a638eefd3b581063ae24d91573d05be) has
[`lib/grapheme`](https://github.com/johnpyp/rattle-libs/tree/e5e4f1ad5a638eefd3b581063ae24d91573d05be/lib/grapheme),
which cuts clusters, words and sentences in Rattle for Unicode 17.0.0. It also takes text in parts and bytes that
aren't UTF-8, which this port doesn't. It is built with `proved = False`, so it has no proofs, and it passes Unicode's
tests. This port has contracts that say where each cut is.

## Features

- **Proved against the annex's rules**, under their own names from GB1 to SB998, in about 200 lines.
- **Unicode 18.0.0**, with the rules for emoji, flags and the conjuncts of Indic scripts.
- **The Rust crate's interface**: the nine methods on `&str`, iterators that also run from the back, and
  `GraphemeCursor`.
- **An iterator stands for its list.** In a proof, `text.graphemes(true)` is the list of clusters, so a `for` loop
  over it needs no more than a loop over any list.
- **No `unsafe`.** Each look into a table is proved to be inside it, so no check is left in the program.

## Quickstart

With only Rust, on any system, you can see what the Rust crate says of the test's texts. This writes a file of about
130 MB:

```bash
git clone https://github.com/jiayaoqijia/unicode-segmentation-rattle.git
(cd unicode-segmentation-rattle/tests/oracle && cargo run --release -- ../vectors/answers.txt)
```

For the rest you need x86-64 Linux with AVX2, gcc, Python 3 and [Bazelisk](https://bazel.build/install/bazelisk),
installed as `bazel`. Rattle has no package manager and no binary release, so build its compiler from source first.
That takes four to six hours, needs [rustup](https://rustup.rs) and 32 GiB of memory, and has to be done once. Rattle's
[README](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/README.md#building-from-source)
says more. Run this in the folder where you ran the commands above:

```bash
# Rattle, at the commit that this repository is proved with
git clone https://github.com/anthropics/rattle.git
git -C rattle checkout 3237c1496
(cd rattle/antt && rustup target add x86_64-unknown-linux-musl)
(cd rattle/rattle && ./bootstrap.sh)
```

Then check every proof, and run the example and the tests:

```bash
cd unicode-segmentation-rattle
bazel build //...
bazel run //example

# Unicode's own tests, and then also the answers of the Rust crate, which the first block wrote
bazel run //tests/vector_test -- $PWD/tests/unicode
bazel run //tests/vector_test -- $PWD/tests/unicode $PWD/tests/vectors/answers.txt
```

The first build also checks the proofs of Rattle's standard library, which took about half an hour on 8 cores. This
library's own proofs take about a minute more.

### In your own project

Add both modules to your `MODULE.bazel`, with the paths of your checkouts:

```starlark
bazel_dep(name = "rattle")
local_path_override(module_name = "rattle", path = "../rattle/rattle")

bazel_dep(name = "unicode_segmentation_rattle")
local_path_override(module_name = "unicode_segmentation_rattle", path = "../unicode-segmentation-rattle")
```

and depend on the library in your `BUILD.bazel`:

```starlark
load("@rattle//bazel:rules.bzl", "rattle_binary")

rattle_binary(
    name = "app",
    deps = [
        "@rattle//library/std",
        "@unicode_segmentation_rattle//unicode_segmentation",
    ],
)
```

## Formal verification

`bazel build` checks the proof of every contract, and makes no executable if one fails. The contracts rest on a
definition in [`unicode_segmentation/specs/Lib.antt`](unicode_segmentation/specs/Lib.antt), which knows nothing of the
code. A place in a text is given by the characters before it, the nearest first, and those after it. The first rule
that applies there decides. This is a part of the rules for clusters:

```
grapheme_break is_extended before after = decide [
    …
    -- GB9: × (Extend | ZWJ)
    (near (gcb [ Extend, ZWJ ]) after, joins),
    …
    -- GB9c: InCB=Linker InCB=Extend* × InCB=Consonant
    (is_extended && near (incb InCB_Linker) (past (incb InCB_Extend) before) && near (incb InCB_Consonant) after, joins),
    …
    -- GB12, GB13: sot (RI RI)* RI × RI, [^RI] (RI RI)* RI × RI
    (is_odd_run (gcb [ Regional_Indicator ]) before && near (gcb [ Regional_Indicator ]) after, joins)
    -- GB999: Any ÷ Any
  ] ÷
```

The other two sets of rules look the same. A text is then cut at each place where a rule says so:

```
pieces breaks before (c ∷ rest) =
    cond (breaks (c ∷ before) rest) ([ c ] ∷ pieces breaks (c ∷ before) rest)
      (onto_first c (pieces breaks (c ∷ before) rest))
```

```mermaid
flowchart LR
    src["<b>unicode_segmentation/src</b><br/>code with contracts"] --> rattle["<b>rattle</b><br/>the compiler"]
    specs["<b>unicode_segmentation/specs</b><br/>the rules of UAX #29"] --> rattle
    rattle --> goals["proof goals"]
    goals --> antt{"<b>AnTT</b><br/>the proof checker"}
    proofs["<b>unicode_segmentation/proofs</b><br/>answers to the goals"] --> antt
    antt -- "each goal is proved" --> exe["x86-64 executable"]
    antt -- "a goal is open" --> stop["no executable"]
    classDef good fill:#d3f9d8,stroke:#2b8a3e,color:#1b1b1b
    classDef bad fill:#ffe3e3,stroke:#c92a2a,color:#1b1b1b
    class exe good
    class stop bad
```

### What is proved

| Function | Promise |
|:--|:--|
| `graphemes`, `grapheme_indices` | The iterator stands for `graphemes is_extended text`, the pieces between the places where `grapheme_break` cuts. With indices, each has the number of bytes before it |
| `split_word_bounds`, `split_word_bound_indices` | The same for `word_break` |
| `split_sentence_bounds`, `split_sentence_bound_indices` | The same for `sentence_break` |
| `unicode_words`, `unicode_word_indices`, `unicode_sentences` | The same, but only the pieces that have an alphabetic character or a number |
| `next` of each iterator | The first piece of the list, which the iterator then no longer has, or `None` if the list is empty |
| `next_back`, for clusters and words | The last piece of the same list, however the calls from both ends are mixed |
| `as_str` | The pieces that are left, joined |
| `GraphemeCursor::is_boundary` | Whether the rules cut at the cursor |
| `next_boundary`, `prev_boundary` | The nearest such place after or before the cursor, to which it moves, or `None` at the end or the start of the text. `Err(InvalidOffset)` exactly if the cursor isn't between two characters or the call doesn't give the whole text |

Nothing panics, and every call ends. [`Listing.antt`](unicode_segmentation/specs/Laws/Listing.antt) has laws for
callers: `graphemes_give_the_text`, `words_give_the_text` and `sentences_give_the_text` say that the pieces joined are
the text.

[`example`](example) uses the contracts. One function shortens a text to a number of clusters, and one reverses a text
without tearing a cluster apart. Each is proved to do that.

### What the proofs rest on

> [!NOTE]
> Formal verification is never absolute. It moves the trust from the code to a smaller set of things.

- **The definition and the contracts.** A proof shows that the code does what they say, not that they say what you
  want. They are the part to review, beside the annex. The proof checker also computes [known
  values](unicode_segmentation/proofs/Examples.antt) from the definition.
- **The data.** [`specs/Data`](unicode_segmentation/specs/Data) has Unicode's ranges as plain lists.
  [`tools/generate.py`](tools/generate.py) made them, and with `--compare` it says whether they are what it reads from
  Unicode's files. The tables in the code come from the same program, but nothing rests on them, because the proof
  checker compares them with the lists and the rules.
- **Rattle.** The proof is as good as AnTT's checker, the front end that reads the source, the contracts of the
  standard library, and the model of the processor and of Linux. Rattle's [threat model](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md)
  lists these, with the holes that are known.
- **The whole program.** Rattle gives its guarantee to an executable, and the contracts of a library hold in one that
  it has verified. [`tests/vector_test`](tests/vector_test) is such a program.

The proofs say nothing about how long a call takes. A program can still end because it has no stack or heap left.

[SOUNDNESS.md](SOUNDNESS.md) has the whole list.

## What it took

Lines, without comments and blank ones:

| Code | Contracts and specification | Proofs |
|--:|--:|--:|
| 2,407 | 3,183 | 2,683 |

Of the code, 1,659 lines are tables, and 1,810 of the specification are Unicode's data and the numbers of the machines.
The rules themselves are about 200 lines. The rest of the specification is mostly laws that lead from the rules to a
machine that reads one character at a time.

## Design

The rules look at the whole text before a place. The code keeps a small number instead, which says all that the rules
can still ask: whether there was an odd number of flag letters, whether an emoji and a joiner came last, and so on.
There are 14 such states for clusters, 24 for words and 11 for sentences.

```mermaid
flowchart LR
    c["<b>character</b>"] --> look["<b>two lookups</b><br/>its kind, of at most 21"]
    look --> step["<b>one step</b><br/>table of state and kind"]
    state["<b>state</b>"] --> step
    step --> next["next state"]
    step --> verdict{"verdict"}
    verdict -- "0: no" --> go["go on"]
    verdict -- "1: yes" --> cut["cut"]
    verdict -- "2 and more" --> ask["<b>look ahead</b><br/>or ask for the kind of cluster"]
    next -.-> state
    classDef stepc fill:#d0ebff,stroke:#1971c2,color:#1b1b1b
    classDef done fill:#d3f9d8,stroke:#2b8a3e,color:#1b1b1b
    class look,step,ask stepc
    class cut done
```

**The proof** has three parts. Each state is a list of answers to what the rules ask, and the checker goes through all
states and kinds to see that the table keeps the answers right and gives the rules' verdict. Each character's kind in
the packed table is compared with Unicode's ranges, one block at a time. The loop then only has to follow the steps.

**From the back**, most places between two characters can be decided by these two alone, and a table says which. For the
others, the code goes back until a character settles the state, and comes forward again.

**A look ahead** is needed for rules WB6, WB7b, WB12 and SB8. The code goes on past the characters that the rule lets it
skip. It then has its answer, and doesn't look at them again for the same reason.

## API

| Part | Available |
|:--|:--|
| `UnicodeSegmentation`, on `&str` | `graphemes`, `grapheme_indices`, `unicode_words`, `unicode_word_indices`, `split_word_bounds`, `split_word_bound_indices`, `unicode_sentences`, `split_sentence_bounds`, `split_sentence_bound_indices` |
| `Graphemes`, `GraphemeIndices`, `UWordBounds`, `UWordBoundIndices` | `Iterator`, `DoubleEndedIterator`, `Clone`, `as_str` |
| `UnicodeWords`, `UnicodeWordIndices` | `Iterator`, `DoubleEndedIterator`, `Clone` |
| `USentenceBounds`, `USentenceBoundIndices`, `UnicodeSentences` | `Iterator`, `Clone` |
| `GraphemeCursor` | `new`, `set_cursor`, `cur_cursor`, `is_boundary`, `next_boundary`, `prev_boundary` |
| `GraphemeIncomplete`, `UNICODE_VERSION` | As in the Rust crate |

### What is missing

- **A text in parts.** Each call of a `GraphemeCursor` has to give the whole text, with 0 as `chunk_start`. Otherwise it
  gives `Err(InvalidOffset)`. So there is no `provide_context`, and `PreContext`, `PrevChunk` and `NextChunk` never
  come.
- `Debug` for the iterators.

It also differs in this:

- Rattle has no `impl` of a trait for `str` itself, so the trait is `UnicodeSegmentation<'a>`, for `&'a str`. Calls look
  the same, but a bound such as `T: UnicodeSegmentation + ?Sized` doesn't work.
- Words from the back are always those from the front. In version 1.14.0 of the Rust crate they sometimes aren't, as
  for two spaces, U+200D, U+2139, U+200D and `a`: from the front it gives two pieces, as the rules say, and from the
  back three.
- `size_hint` can have closer bounds than in the Rust crate: for sentences, and for words in ASCII.

### How long a call takes

From the front, the time for a text grows in proportion to its length. From the back, a long run of flags
makes it grow with the square of the run's length, since each step has to look at the run again. For 4,000 flag
letters, clusters from the back took 22 µs a character, and 27 ns in the Rust crate. With words, both have this. The
Rust crate also has it with sentences, for many spaces after a full stop, and this port doesn't. `prev_boundary` and
`is_boundary` look back over a run of flags too. Limit the length of a text from strangers before you go through it from
the back.

## Use it with an AI model

[`skills/unicode-segmentation-rattle`](skills/unicode-segmentation-rattle/SKILL.md) is a skill for Claude Code and
other tools that read [Agent Skills](https://agentskills.io). It tells the model how to add the library to a project,
what each function promises, and how to use that in a proof. In Claude Code:

```
/plugin marketplace add jiayaoqijia/unicode-segmentation-rattle
/plugin install unicode-segmentation-rattle@unicode-segmentation-rattle
```

Or copy the folder into your tool's folder of skills:

```bash
mkdir -p ~/.claude/skills
cp -r skills/unicode-segmentation-rattle ~/.claude/skills/
```

Then ask for what you need, for example:

> Shorten each title to 40 characters as a reader counts them, and prove that no emoji is cut in two.

Rattle's own [two skills](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56/skills)
help with the language and its proofs, so install them too.

## Layout

| Folder | Contents |
|:--|:--|
| [`unicode_segmentation/src`](unicode_segmentation/src) | The code, with its contracts |
| [`unicode_segmentation/specs`](unicode_segmentation/specs) | The rules in `Lib.antt`, Unicode's data in `Data`, the machines, and laws |
| [`unicode_segmentation/proofs`](unicode_segmentation/proofs) | The proofs |
| [`example`](example) | A small program with contracts and their proofs, to start from |
| [`skills`](skills) | The [skill for AI models](#use-it-with-an-ai-model) |
| [`tests/unicode`](tests/unicode) | Unicode's own tests |
| [`tests/oracle`](tests/oracle) | A Rust program that writes what the Rust crate says |
| [`tests/vector_test`](tests/vector_test) | The proved program that runs both |
| [`tools`](tools) | The program that makes the data and the tables from Unicode's files |
| [`bench`](bench) | The benchmarks, here and in Rust |

## Tests

The proved program passes all of Unicode's tests for version 18.0.0: 853 for clusters, 1,944 for words and 512 for
sentences. Clusters and words run from both ends. It then compares itself with the Rust crate 1.14.0:

- all texts of up to three characters out of 69, one for each combination of the properties that the rules ask for;
- 400,000 random texts of 4 to 14 of these characters, with few kinds in each text, so that long runs come up;
- every character of Unicode in five surroundings, with one checksum for 256 of them.

For each text it compares all nine methods, clusters also from the back, and for some of them the cursor at every byte,
`as_str` and `size_hint` after steps from both ends. That makes 1,474,345 checks, and they all pass. Half of them say
that this library's words from the back are those from the front. The Rust crate's own are not for 2 of the texts. The
[quickstart](#quickstart) has the commands.

<details>
<summary><b>Thirty-four planted bugs, and the build refused each of them</b></summary>

A contract can be proved and still say too little. As a check on that, these bugs were planted one at a time.

In the tables of the rules, where one entry is wrong:

- GB3: a break between CR and LF
- GB6: a break between two L of Hangul
- GB9: a break before an Extend
- GB9a: no break before a SpacingMark in legacy clusters
- GB9c: a break between a linker and a consonant
- GB11: a break inside an emoji that ZWJ joins
- GB12 and GB13: a break inside a flag
- GB999: no break between two other characters
- WB4: a break before an Extend
- WB5: a break between two letters
- WB6: a break before the colon in a word
- WB11: a break in a number after its comma
- WB15: a break inside a flag
- SB6: a break in a number after its dot
- SB998: a break between two other characters

In the other tables, and in how the code reads them:

- one word of the packed table of characters is wrong
- a state that depends on the text before is called settled
- the characters from U+E0000 on are looked up one block too early
- legacy and extended clusters are swapped
- SB8: an uppercase letter lets the sentence go on

In the loops and the iterators:

- the state found from the back isn't used
- a piece has the place where it ends
- the last piece is found with the wrong text after it
- the last piece is compared with its last character only
- a letter in the last piece before the end is forgotten
- `unicode_words` gives what has no letter
- `unicode_words` from the back does
- `size_hint` promises two pieces
- `as_str` keeps what the back has given
- `grapheme_indices` always gives extended clusters

In the cursor:

- there is no boundary at the end of the text
- `next_boundary` says where the cluster starts
- `prev_boundary` doesn't move the cursor
- a part of the text is taken for the whole

Some proofs name the steps of the code, so a build also refuses a change there that does no harm. Four more bugs were
refused only because a step had another name. They aren't counted.

The build accepts these two, because no contract speaks of them, and the tests find each: a wrong `size_hint` in
`Graphemes`, and another number in `UNICODE_VERSION`.

</details>

## Benchmarks

Nanoseconds for each character, and the lower the better. `Rust` is `unicode-segmentation` 1.14.0, compiled by rustc
1.97 with LTO. Rattle always assumes a processor with AVX2, and the last column lets rustc assume it too. `mixed` is
prose in eight languages, and `emoji` has joined ones, skin tones and flags.

| Text | Call | This crate | Rust | Rust with AVX2 |
|:--|:--|--:|--:|--:|
| ASCII | `graphemes(true)` | 6.7 | **4.9** | 5.2 |
|  | the same, `.rev()` | **6.7** | 22.6 | 24.6 |
|  | `graphemes(false)` | 6.3 | **5.0** | 5.6 |
|  | `split_word_bounds` | **5.8** | 14.3 | 14.1 |
|  | the same, `.rev()` | **6.9** | 21.6 | 20.8 |
|  | `unicode_words` | 6.1 | 5.7 | **5.3** |
|  | `split_sentence_bounds` | **3.2** | 15.9 | 17.5 |
|  | `GraphemeCursor::next_boundary` | **11.5** | 25.2 | 30.7 |
| mixed | `graphemes(true)` | **7.3** | 29.9 | 32.2 |
|  | the same, `.rev()` | **8.7** | 30.2 | 32.6 |
|  | `graphemes(false)` | **7.2** | 29.4 | 32.0 |
|  | `split_word_bounds` | **7.0** | 20.7 | 20.8 |
|  | the same, `.rev()` | **9.7** | 29.2 | 29.1 |
|  | `unicode_words` | **7.4** | 26.4 | 26.2 |
|  | `split_sentence_bounds` | **3.8** | 23.2 | 24.2 |
|  | `GraphemeCursor::next_boundary` | **13.7** | 33.1 | 38.4 |
| emoji | `graphemes(true)` | **6.5** | 39.9 | 43.5 |
|  | the same, `.rev()` | **19.8** | 31.3 | 33.5 |
|  | `graphemes(false)` | **6.6** | 40.1 | 43.4 |
|  | `split_word_bounds` | **8.5** | 26.1 | 24.3 |
|  | the same, `.rev()` | **18.8** | 48.6 | 47.8 |
|  | `unicode_words` | **8.0** | 59.6 | 58.7 |
|  | `split_sentence_bounds` | **4.9** | 21.4 | 22.1 |
|  | `GraphemeCursor::next_boundary` | **16.0** | 37.7 | 41.2 |
| 4,000 flag letters | `graphemes(true).rev()` | 21642 | **26.9** | 28.9 |
|  | `split_word_bounds().rev()` | 25535 | **14245** | 14300 |
| `a.` and 4,000 spaces | `split_sentence_bounds` | **3.7** | 6787 | 9197 |

These are the best of 246 runs on a shared cloud machine (Intel Xeon at 2.2 GHz) that others were using at the time, so
small differences mean little. The Rust crate has shortcuts for ASCII in `graphemes` and `unicode_words`, and is ahead
there. Elsewhere it looks each character up with a binary search, and this port reads two tables.
`bazel run //bench` and `cargo run --release` in `bench/rust` time the same source.

## FAQ

### Should I use extended or legacy clusters?

Extended ones, `graphemes(true)`, as the annex says. Legacy clusters leave out rules GB9a, GB9b and GB9c, and are there
for old programs.

### Why does it end a sentence after "Mr."?

Because the rules do. They know no abbreviations and no language. The annex says that a program may adapt them, and
this one doesn't.

### Does the number of clusters say how wide a text is?

No. In a terminal, a cluster can take no column, one or two. That is another table.

### Can I use it on text from strangers?

No text makes it panic, run forever or touch memory that it shouldn't. But one cluster can be as long as the text, with
any number of accents on one letter, and [some calls are slow](#how-long-a-call-takes) for such text. The next answer
still holds.

### Is it ready for production?

No. Rattle is a research preview, and this code has had no security audit and has no users yet.

### Can I use it from Rust or C?

No. Rattle looks like Rust, but it's a language of its own, and there is no C interface. Use `unicode-segmentation`
there.

### Do I have to read the proofs?

No. Each build checks them, and refuses a proof with a hole or with an axiom that the build file doesn't list. None
is listed here. Read the contracts in `src` and the rules in `specs/Lib.antt`.

### What happens if I change the code?

The build fails until the proofs fit again. `bazel run //unicode_segmentation:unicode_segmentation.dev` is faster than a
build and lists the goals that are open, but it gives no verdict.

### Why is there no CI badge?

There is no CI. Checking the proofs needs a large machine, so each version is built and tested on a Linux machine
before it is pushed.

## Security

Nobody has audited this code. If you think that you have found a security bug, please report it
[privately](https://github.com/jiayaoqijia/unicode-segmentation-rattle/security/advisories/new), and not in a public
issue. [SECURITY.md](SECURITY.md) says what counts as one. A contract that is proved but says the wrong thing does.

## Contributing

Issues and pull requests are welcome. [CONTRIBUTING.md](CONTRIBUTING.md) says what a change needs.

## License and credits

unicode-segmentation-rattle is free software under the [GNU General Public License, version 3](LICENSE). You may use,
study, change and share it. If you distribute a program that contains it, that program has to be under a compatible
license, with its source.

The interface follows [`unicode-segmentation`](https://github.com/unicode-rs/unicode-segmentation), copyright 2015, The
Rust Project Developers, which is under the [MIT](licenses/unicode-segmentation/LICENSE-MIT) or
[Apache-2.0](licenses/unicode-segmentation/LICENSE-APACHE) license. Its authors have no part in this port. The rules,
the data and the test files are [Unicode's](licenses/unicode/LICENSE-UNICODE). The search trees in the proofs are from
[unicode-normalization-rattle](https://github.com/jiayaoqijia/unicode-normalization-rattle), commit `c33b87b`, by the
same author. [THIRD_PARTY.md](THIRD_PARTY.md) says what comes from where.

The layout of this page follows [mlkem-native](https://github.com/pq-code-package/mlkem-native) and
[ETH2030](https://github.com/alt-research/eth2030).
