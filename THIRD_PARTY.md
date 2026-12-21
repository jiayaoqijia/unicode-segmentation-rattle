# Third-party sources

What is new here is under the [GNU General Public License, version 3](LICENSE). This page lists what comes from
elsewhere, and whose terms still hold for it.

## The Rust crate `unicode-segmentation`

By kwantam, Manish Goregaokar and the other authors of
[unicode-rs](https://github.com/unicode-rs/unicode-segmentation), copyright (c) 2015 The Rust Project Developers, under
the [MIT](licenses/unicode-segmentation/LICENSE-MIT) or [Apache-2.0](licenses/unicode-segmentation/LICENSE-APACHE)
license, as you choose ([COPYRIGHT](licenses/unicode-segmentation/COPYRIGHT)).

| Files | Follow |
|:--|:--|
| `unicode_segmentation/src/lib.rt`, `graphemes.rt`, `words.rt`, `sentences.rt`, `cursor.rt` | The interface of version 1.14.0: the names, the signatures and what each function does. The code is new, and so is its method |

`tests/oracle` and `bench/rust` depend on the crate, and `cargo` downloads it. No copy of it is in this repository.

## Unicode

Copyright (c) 1991-2026 Unicode, Inc., under the [Unicode License v3](licenses/unicode/LICENSE-UNICODE). All of it is of
version 18.0.0, from <https://www.unicode.org/Public/18.0.0/ucd/>.

| Files | Have |
|:--|:--|
| `unicode_segmentation/specs/Data` | The properties of `GraphemeBreakProperty.txt`, `WordBreakProperty.txt`, `SentenceBreakProperty.txt`, `emoji-data.txt`, `DerivedCoreProperties.txt` and `DerivedGeneralCategory.txt`, as `tools/generate.py` read them |
| `unicode_segmentation/src/tables.rt` | The same data, packed, and the rules as tables |
| `tests/unicode` | `GraphemeBreakTest.txt`, `WordBreakTest.txt` and `SentenceBreakTest.txt`, unchanged, with their license beside them |

A program that contains the tables contains that data. Unicode and the Unicode Logo are registered trademarks of
Unicode, Inc.

The definition in `unicode_segmentation/specs/Lib.antt` follows revision 49 of [UAX
#29](https://www.unicode.org/reports/tr29/tr29-49.html). It has the annex's names for its rules and properties, and each
rule's formula in a comment.

## unicode-normalization-rattle

`unicode_segmentation/specs/Laws/Trees.antt`, up to its line that says so, is from
[unicode-normalization-rattle](https://github.com/jiayaoqijia/unicode-normalization-rattle), commit `c33b87b`, by the
same author and under the same license. It turns a sorted list of ranges into a tree. The idea of proving a packed table
equal to such a list, one block at a time, is from there and from
[unicode-ident-rattle](https://github.com/jiayaoqijia/unicode-ident-rattle), commit `1262284`.

## Segmentation elsewhere in Rattle

The [README](README.md#related-work) names another project. Nothing here comes from it.

## The random numbers of the test

`tests/vector_test/src/cases.rs` has a linear congruential generator with the multiplier and the increment that
Donald Knuth gives for MMIX.

## Needed to build

[Rattle](https://github.com/anthropics/rattle) and its standard library are under the Apache License 2.0. They aren't
part of this repository, but a program that you build contains parts of them.
