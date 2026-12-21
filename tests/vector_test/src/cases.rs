// Copyright 2026 The unicode-segmentation-rattle Authors
// SPDX-License-Identifier: GPL-3.0-only

// The cases of the test. Both programs compile this file: the oracle with the Rust crate, whose answers it writes, and
// the test with this library, whose answers it compares with the file.

use unicode_segmentation::{GraphemeCursor, UNICODE_VERSION, UnicodeSegmentation};

// One character for each combination of properties that the rules ask for: Grapheme_Cluster_Break,
// Indic_Conjunct_Break, Word_Break, Sentence_Break, Extended_Pictographic, and whether it is a letter or a number.
const KINDS: [u32; 69] = [
    0x0, 0x9, 0xA, 0xB, 0xD, 0x20, 0x21, 0x22, 0x23, 0x27, 0x28, 0x2C, 0x2D, 0x2E, 0x30, 0x3A, 0x41, 0x5F, 0x61, 0x85,
    0xA0, 0xA9, 0xAD, 0xB2, 0xB7, 0xB8, 0x1BB, 0x300, 0x345, 0x589, 0x5D0, 0x5F3, 0x600, 0x66B, 0x66C, 0x70F, 0x903,
    0x915, 0x94D, 0xD4E, 0xE01, 0xE33, 0xF3E, 0x1000, 0x102B, 0x1100, 0x1160, 0x11A8, 0x16EE, 0x1CF5, 0x200B, 0x200C,
    0x200D, 0x2018, 0x202F, 0x203C, 0x2044, 0x2139, 0x2160, 0x2170, 0x24C2, 0x3007, 0x3031, 0x309B, 0xAC00, 0xAC01,
    0xFF07, 0x1F1E6, 0x1F3FB,
];

const TEXTS: usize = 400000;

struct Random {
    state: u64,
}

impl Random {
    fn below(&mut self, end: usize) -> usize {
        self.state = self.state.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
        ((self.state >> 33) % end as u64) as usize
    }
}

const DIGITS: &[u8; 16] = b"0123456789ABCDEF";

fn hex(line: &mut String, code: u32) {
    let mut shift = 24;
    while shift > 4 && code >> (shift - 4) == 0 {
        shift -= 4;
    }
    while shift > 0 {
        shift -= 4;
        line.push(DIGITS[(code >> shift & 15) as usize] as char);
    }
}

fn number(line: &mut String, n: usize) {
    line.push_str(&n.to_string());
}

// The place of each piece. The other methods have to say the same, from the front and from the back.
macro_rules! places {
    ($line:expr, $text:expr, $mark:expr, $indices:expr, $pieces:expr) => {{
        $line.push_str($mark);
        let mut pieces = $pieces;
        let mut agrees = true;
        for (at, piece) in $indices {
            $line.push(' ');
            number($line, at);
            if &$text[at..at + piece.len()] != piece || pieces.next() != Some(piece) {
                agrees = false;
            }
        }
        if !agrees || pieces.next().is_some() {
            $line.push_str(" (differs without places)");
        }
    }};
}

macro_rules! from_the_back {
    ($indices:expr, $again:expr, $pieces:expr) => {{
        let mut all: Vec<(usize, &str)> = Vec::new();
        for item in $indices {
            all.push(item);
        }
        let mut agrees = true;
        let mut count = all.len();
        let mut pieces = $pieces.rev();
        for item in $again.rev() {
            if count == 0 || item != all[count - 1] || pieces.next() != Some(item.1) {
                agrees = false;
                break;
            }
            count -= 1;
        }
        agrees && count == 0
    }};
}

fn answer(line: &mut String, given: Option<usize>) {
    line.push(' ');
    match given {
        Some(at) => number(line, at),
        None => line.push('-'),
    }
}

fn cursor(line: &mut String, text: &str, is_extended: bool) {
    line.push_str(" cursor");
    for at in 0..text.len() + 2 {
        let mut cursor = GraphemeCursor::new(0, text.len(), is_extended);
        cursor.set_cursor(at);
        match cursor.is_boundary(text, 0) {
            Ok(is) => line.push_str(if is { " y" } else { " n" }),
            Err(_) => {
                // At a place that is none, all three say so. The crate says `None` at an end, which a place that is none
                // can't be.
                line.push_str(" x");
                continue;
            }
        }
        let mut cursor = GraphemeCursor::new(at, text.len(), is_extended);
        answer(line, cursor.next_boundary(text, 0).unwrap_or(Some(usize::MAX)));
        answer(line, Some(cursor.cur_cursor()));
        let mut cursor = GraphemeCursor::new(at, text.len(), is_extended);
        answer(line, cursor.prev_boundary(text, 0).unwrap_or(Some(usize::MAX)));
        answer(line, Some(cursor.cur_cursor()));
    }
}

fn pieces(line: &mut String, text: &str) {
    places!(line, text, " extended", text.grapheme_indices(true), text.graphemes(true));
    places!(line, text, " legacy", text.grapheme_indices(false), text.graphemes(false));
    places!(line, text, " words", text.split_word_bound_indices(), text.split_word_bounds());
    places!(line, text, " with letters", text.unicode_word_indices(), text.unicode_words());
    places!(line, text, " sentences", text.split_sentence_bound_indices(), text.split_sentence_bounds());
    line.push(' ');
    let mut count = 0;
    for piece in text.unicode_sentences() {
        count += piece.len();
    }
    number(line, count);
    if !from_the_back!(text.grapheme_indices(true), text.grapheme_indices(true), text.graphemes(true))
        || !from_the_back!(text.grapheme_indices(false), text.grapheme_indices(false), text.graphemes(false))
    {
        line.push_str(" (others from the back)");
    }
}

/// Whether the words from the back are those from the front.
fn words_from_the_back(text: &str) -> bool {
    from_the_back!(text.split_word_bound_indices(), text.split_word_bound_indices(), text.split_word_bounds())
        && from_the_back!(text.unicode_word_indices(), text.unicode_word_indices(), text.unicode_words())
}

/// What is left after a few steps from both ends, and the bounds on how many pieces there are.
fn left(line: &mut String, text: &str) {
    let mut one = text.graphemes(true);
    let mut two = text.split_word_bounds();
    let mut three = text.unicode_words();
    // For words in ASCII, the crate gives no upper bound, and this library does.
    let is_ascii = text.is_ascii();
    for turn in 0..5 {
        for (rest, hint) in [(one.as_str(), one.size_hint()), (two.as_str(), two.size_hint()), ("", three.size_hint())] {
            line.push(' ');
            number(line, rest.len());
            answer(line, Some(hint.0));
            answer(line, if is_ascii { None } else { hint.1 });
        }
        let _ = one.next();
        let _ = two.next();
        if turn % 2 == 0 {
            let _ = one.next_back();
        }
        let _ = three.next();
    }
}

fn case(tell: &mut impl FnMut(char, String), codes: &[u32], is_long: bool) {
    let mut line = String::new();
    let mut text = String::new();
    for (i, &code) in codes.iter().enumerate() {
        if i > 0 {
            line.push('+');
        }
        hex(&mut line, code);
        text.push(char::from_u32(code).unwrap());
    }
    let mut back = line.clone();
    pieces(&mut line, &text);
    if is_long {
        cursor(&mut line, &text, true);
        cursor(&mut line, &text, false);
        left(&mut line, &text);
    }
    tell('a', line);
    back.push_str(if words_from_the_back(&text) { " same" } else { " others from the back" });
    tell('b', back);
}

/// Each character of Unicode with a letter around it, and after some that the rules look back at. A line has the
/// checksum of the answers for 256 characters.
fn every_character(tell: &mut impl FnMut(char, String)) {
    let around = [('a', 'a'), ('\u{200D}', '1'), ('\u{94D}', '\u{915}'), ('.', ' '), ('\u{1F600}', '\u{200D}')];
    let mut line = String::new();
    let mut sum = 0xCBF29CE484222325u64;
    for code in 0..0x110000u32 {
        if let Some(c) = char::from_u32(code) {
            for (before, after) in around {
                let mut text = String::new();
                text.push(before);
                text.push(c);
                text.push(after);
                text.push(c);
                line.clear();
                pieces(&mut line, &text);
                for byte in line.bytes() {
                    sum = (sum ^ byte as u64).wrapping_mul(0x100000001B3);
                }
            }
        }
        if code % 256 == 255 {
            let mut line = String::from("to ");
            hex(&mut line, code);
            line.push(' ');
            line.push_str(&sum.to_string());
            tell('a', line);
        }
    }
}

pub fn all(tell: &mut impl FnMut(char, String)) {
    tell('a', format!("Unicode {}.{}.{}", UNICODE_VERSION.0, UNICODE_VERSION.1, UNICODE_VERSION.2));
    case(tell, &[], true);
    for one in KINDS {
        case(tell, &[one], true);
        for two in KINDS {
            case(tell, &[one, two], true);
            for three in KINDS {
                case(tell, &[one, two, three], false);
            }
        }
    }
    // Two spaces before a joiner and an emoji that is a letter too, where the crate goes wrong from the back
    case(tell, &[0x20, 0x20, 0x200D, 0x2139, 0x200D, 0x61], true);
    let mut random = Random { state: 20261221 };
    for turn in 0..TEXTS {
        // Few kinds in one text, so that long runs of the same kind come up.
        let mut palette = [0u32; 6];
        for entry in palette.iter_mut() {
            *entry = KINDS[random.below(69)];
        }
        let kinds = 1 + random.below(6);
        let count = 4 + random.below(11);
        let mut codes: Vec<u32> = Vec::new();
        for _ in 0..count {
            codes.push(palette[random.below(kinds)]);
        }
        case(tell, &codes, turn % 8 == 0);
    }
    every_character(tell);
}
