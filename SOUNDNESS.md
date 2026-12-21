# What the proofs show

Rattle checks a proof about each program that it builds. This page says what the proofs here claim, what they rest on
and what they leave open. Rattle's own [threat
model](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md)
has the details.

## What is proved

**A text is cut exactly where the rules of UAX #29 say**, for Unicode 18.0.0 and for every text: into extended and
legacy grapheme clusters, words and sentences. The rules are `grapheme_break`, `word_break` and `sentence_break` in
[`unicode_segmentation/specs/Lib.antt`](unicode_segmentation/specs/Lib.antt). The contracts are in
[`unicode_segmentation/src/lib.rt`](unicode_segmentation/src/lib.rt), and say which list each iterator stands for.

**Each iterator gives its list**, from the front and, for clusters and words, from the back, also if the two are mixed.
`as_str` gives what is left.

**`unicode_words`, `unicode_word_indices` and `unicode_sentences` give the pieces that have an alphabetic character or a
number**, and no others.

**Joined, the pieces are the text.** Each consists of whole characters, since the definition cuts between characters.

**A `GraphemeCursor` finds the nearest cut** on either side, says whether there is one where it is, and gives
`Err(InvalidOffset)` exactly if it isn't between two characters or didn't get the whole text.

**They never panic, and always end.**

**Every program that Bazel builds here has no undefined behaviour, whatever its input.** Those are the ones in
`example`, `tests/vector_test` and `bench`. None reads or writes out of bounds, or uses freed or uninitialised memory.

- The proof covers a program with every crate below it, and with Rattle's standard library.
- It reaches down to the x86-64 executable.
- No crate here has `unsafe` code, calls foreign code, sets `proved = False`, lists modules as `unproved` or adds an
  axiom.

A program of yours that uses the library needs its own build, and gets its own proof.

## What is not proved

| Question | What there is instead |
|:--|:--|
| Does `specs/Data` have what Unicode's files say? | `tools/generate.py --compare` reads the files again, and the tests compare every character with the Rust crate |
| Are the bounds of `size_hint` right? | They are proved for the parts that the iterators are made of, but Rattle's `Iterator` has no clause for `size_hint`, so a caller can't use that. The tests compare it with the Rust crate |
| Is it fast? | [Benchmarks](README.md#benchmarks). From the back, [a long run of flags](README.md#how-long-a-call-takes) takes time that grows with the square of its length |
| Can a program run out of memory or stack? | Nothing. Either one ends the program, and the theorem allows that |

## What the proofs rest on

- **The definition of the rules.** It is about 200 lines, with the annex's formula beside each rule.
  [`unicode_segmentation/proofs/Examples.antt`](unicode_segmentation/proofs/Examples.antt) has known values that the
  proof checker computes from it. The proved code passes Unicode's own tests, which it couldn't if the definition said
  something else there.
- **Unicode's data**, as lists of ranges in [`unicode_segmentation/specs/Data`](unicode_segmentation/specs/Data).
- **The contracts.** A proof shows that the code does what they say, not that they say what you want.
- **AnTT**, which checks the proofs. It is new.
- **Rattle's front end**, which turns the source into the form that the proofs are about. It isn't proved correct, and
  is known to compile some programs wrongly. Such a program still gets its proof, but of something other than what the
  source says. The tests run a program that was proved, so they would show a wrong result.
- **The definitions**: what that form means, the logic, and the contracts of the standard library.
- **The machine model**: an x86-64-v3 processor and Linux, as Rattle describes them.
- **The build**: Rattle's own executable, Bazel and its caches.

The tables in the code, and the lists in `specs/Machines` of what each state stands for, are not in this list. If one
of them is wrong, the proof fails.

## Known problems

- Rattle is a research preview. Its authors list known holes, such as stale proof caches, and expect more.
- The proofs were checked with commit `3237c1496` of Rattle only, and on one kind of machine.
- The last check used Bazel's disk cache from earlier builds.

## Check it yourself

The [quickstart](README.md#quickstart) has the steps. Trust Bazel's exit status: `bazel build //...` ends with 0 only
if every proof was accepted. If any axiom was used, Rattle prints it and lists it in `NAME.verdict.axioms`. There
should be none.
