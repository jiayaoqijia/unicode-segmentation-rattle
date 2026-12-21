---
name: unicode-segmentation-rattle
description: "Use unicode-segmentation-rattle, proved text segmentation (UAX #29) for Rattle. Use when Rattle code (.rt files) has to count, cut, reverse or shorten text by what a reader sees as characters, find words or sentences, when porting Rust code that uses the `unicode-segmentation` crate, or when a proof has to say where a text is cut."
license: GPL-3.0-only
---

# unicode-segmentation-rattle

Grapheme clusters, words and sentences by the rules of Unicode 18.0.0. The contracts are proved, so your own proofs can
build on them.

## Set up

Rattle builds on x86-64 Linux only. On another system, work in a Linux machine that has a built checkout of
[Rattle](https://github.com/anthropics/rattle). This library is proved with Rattle's commit `3237c1496`.

1. Look for a checkout of `unicode-segmentation-rattle`. If there is none, clone
   `https://github.com/jiayaoqijia/unicode-segmentation-rattle.git` beside the project.
2. Add this to the project's `MODULE.bazel`, with the real paths. Every module has to use the same `rattle`.

   ```starlark
   bazel_dep(name = "rattle")
   local_path_override(module_name = "rattle", path = "../rattle/rattle")

   bazel_dep(name = "unicode_segmentation_rattle")
   local_path_override(module_name = "unicode_segmentation_rattle", path = "../unicode-segmentation-rattle")
   ```

3. Add `"@unicode_segmentation_rattle//unicode_segmentation"` to the `deps` of the target in `BUILD.bazel`, beside
   `"@rattle//library/std"`.

[`example`](../../example) is a whole program with contracts and their proofs. Copy from it, since every build of the
library checks it.

## Call it

```rattle
use unicode_segmentation::{GraphemeCursor, UnicodeSegmentation};

let text = "a\u{1F44D}\u{1F3FD}\u{1F1EF}\u{1F1F5}";              // a letter, a thumb with a skin tone, a flag
let count = text.graphemes(true).count();                        // 3
let last = text.grapheme_indices(true).next_back();              // Some((9, the flag))
for word in "Mr. Fox can't jump".unicode_words() { .. }          // Mr, Fox, can't, jump

let mut cursor = GraphemeCursor::new(0, text.len(), true);
let next = cursor.next_boundary(text, 0);                        // Ok(Some(1))
```

- **`graphemes(true)`** gives extended clusters, which is what you want. `false` is for old programs.
- **Words or bounds?** `unicode_words` gives only what has a letter or a number. `split_word_bounds` gives everything,
  spaces and punctuation too. The same holds for `unicode_sentences` and `split_sentence_bounds`.
- **Sentences** only go forward. The rules know no abbreviations, so "Mr. Fox" is cut after "Mr. ".
- **A `GraphemeCursor` needs the whole text** in each call, with 0 as the second argument. Otherwise it gives
  `Err(InvalidOffset)`. There is no `provide_context`.
- **The trait has a lifetime** and is for `&str`: `UnicodeSegmentation<'a> for &'a str`. A `String` works through
  `text.as_str()`. Don't write a bound `T: UnicodeSegmentation`.
- **From the back**, a long run of flags takes time that grows with the square of its length. Limit the length of a
  text from strangers.

## Prove with it

An iterator's value in a clause or an invariant is the list of what it is going to give.
`Rattle.unicode_segmentation.specs` has the definitions, on lists of bytes:

| Word | Meaning |
|:--|:--|
| `graphemes is_extended text` | The clusters, as a list of lists of bytes |
| `word_bounds text`, `sentence_bounds text` | The same for words and sentences, with all that is between them |
| `numbered 0 pieces` | Each piece with its first byte's number |
| `word_indices text`, `sentences text` | Such pairs, only those with a letter or a number. `texts` takes the numbers off |
| `joined pieces` | The pieces one after another |
| `grapheme_break is_extended before after` | Whether the rules cut between these characters. `before` starts with the nearest. `word_break` and `sentence_break` have no first argument |

| After | The fact is |
|:--|:--|
| `text.graphemes(true)` | The iterator is `graphemes true text.now` |
| `clusters.next()` or `for cluster in ..` | The list was `cluster.now ∷` the new list, or `[]` |
| `clusters.next_back()` | The list was the new list `++ [ cluster.now ]`, or `[]` |
| `clusters.as_str()` | `joined` of the list |
| `cursor.is_boundary(text, 0)` | `cuts_at` of `specs.Cutting`, if `IsPlace` holds, and else `Err types.InvalidOffset` |

So for a loop with `next`, an invariant such as `now.kept ++ joined now.clusters ≡ joined (graphemes true now.text.now)`
is proved by the tactic alone, if `append_assoc` and `append-nil` are in its rule set.
[`example/proofs`](../../example/proofs) has two such loops, one from the back.

`graphemes`, `word_bounds` and `sentence_bounds` are `unfoldable`. Most proofs don't need to look inside.
`Rattle.unicode_segmentation.specs.Laws.Listing` has laws for callers:

| Lemma | Says |
|:--|:--|
| `graphemes_give_the_text is_extended text good` | `joined (graphemes is_extended text) ≡ text`, for `good : IsUtf8 text` |
| `words_give_the_text`, `sentences_give_the_text` | The same for `word_bounds` and `sentence_bounds` |
| `texts-numbered start pieces` | `texts (numbered start pieces) ≡ pieces` |

## Check your work

- `bazel run //PACKAGE:NAME.dev` lists open goals in seconds to minutes, but gives no verdict. Only `bazel build` with
  exit status 0 does.
- The first build also checks Rattle's standard library, which takes about half an hour on 8 cores.
- If a goal stays open, strengthen an invariant or add a lemma. Don't weaken a contract, and don't use `unproved`,
  `proved = False` or an axiom, because then the proof says nothing.
- Rattle's own `rattle` and `antt` skills explain contracts, invariants and tactics.

## License

The library is under GPL-3.0, and Unicode's data in it under the Unicode License. Tell the user if their project isn't
under a compatible license, because a program that contains the library can then not be distributed.
