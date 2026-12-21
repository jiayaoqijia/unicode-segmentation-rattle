// Copyright 2026 The unicode-segmentation-rattle Authors
// SPDX-License-Identifier: GPL-3.0-only

// Times the iterators on ASCII, on text in several languages and on emoji. This file also compiles against the Rust
// crate `unicode-segmentation`, with which it compares: see README.md.

use std::hint::black_box;
use std::time::Instant;
use unicode_segmentation::{GraphemeCursor, UnicodeSegmentation};

const RUNS: usize = 41;
const CHARS: usize = 20000;

const ASCII: [&str; 1] =
    ["The library was quiet on Sunday, and nobody noticed that 3 of the 12 lamps had gone out. \"Odd,\" she said. "];

const MIXED: [&str; 8] = [
    "The library was quiet on Sunday, and nobody noticed that 3 of the 12 lamps had gone out. ",
    "L'été dernier, l'élève a rêvé d'une île où même les forêts étaient très étranges, là-bas. ",
    "Buổi sáng hôm ấy trời mưa, những đứa trẻ vẫn chạy ra đường để đến trường thật sớm. ",
    "Το πρωί ο ήλιος έλαμπε πάνω από τη θάλασσα και οι ψαράδες γύριζαν στο λιμάνι. ",
    "सुबह की धूप में बच्चे नदी के किनारे खेल रहे थे और उनकी माँ उन्हें देख रही थी। ",
    "아침에 비가 내렸지만 아이들은 우산을 쓰고 학교까지 걸어갔습니다. ",
    "朝の雨はすぐに止み、子供たちは川のそばで遊んでいました。ガラスの窓が光る。 ",
    "كانَ الصَّباحُ هادِئًا، وَجَلَسَ الأَوْلادُ قُرْبَ النَّهْرِ يَقْرَؤونَ كِتابًا. ",
];

const EMOJI: [&str; 6] = [
    "\u{1F600}\u{1F680}\u{1F339}",
    "\u{1F468}\u{200D}\u{1F469}\u{200D}\u{1F467}\u{200D}\u{1F466}",
    "\u{1F1EB}\u{1F1F7}\u{1F1EF}\u{1F1F5}\u{1F1E7}\u{1F1F7}",
    "\u{1F44D}\u{1F3FD}\u{1F44B}\u{1F3FF}",
    "\u{2764}\u{FE0F}\u{200D}\u{1F525}\u{2600}\u{FE0F}",
    "\u{1F3F4}\u{200D}\u{2620}\u{FE0F}",
];

fn repeated(parts: &[&str]) -> String {
    let mut text = String::new();
    let mut count = 0;
    while count < CHARS {
        for part in parts {
            text.push_str(part);
            count += part.chars().count();
        }
    }
    text
}

fn best(count: usize, mut run: impl FnMut() -> usize) -> u64 {
    let mut least = u64::MAX;
    for _ in 0..RUNS {
        let start = Instant::now();
        black_box(run());
        least = least.min(start.elapsed().as_nanos() as u64);
    }
    least * 1000 / count as u64
}

macro_rules! time {
    ($name:expr, $text:expr, $what:expr, $pieces:expr) => {{
        let count = $text.chars().count();
        let time = best(count, || {
            let mut sum = 0usize;
            for piece in $pieces {
                sum = sum.wrapping_mul(31).wrapping_add(piece.len());
            }
            sum
        });
        println!("{:<6} {:<26} {:>4}.{:03} ns a character", $name, $what, time / 1000, time % 1000);
    }};
}

fn one(name: &str, text: &str) {
    time!(name, text, "graphemes", black_box(text).graphemes(true));
    time!(name, text, "graphemes, from the back", black_box(text).graphemes(true).rev());
    time!(name, text, "legacy graphemes", black_box(text).graphemes(false));
    time!(name, text, "split_word_bounds", black_box(text).split_word_bounds());
    time!(name, text, "the same, from the back", black_box(text).split_word_bounds().rev());
    time!(name, text, "unicode_words", black_box(text).unicode_words());
    time!(name, text, "split_sentence_bounds", black_box(text).split_sentence_bounds());
    let count = text.chars().count();
    let time = best(count, || {
        let text = black_box(text);
        let mut cursor = GraphemeCursor::new(0, text.len(), true);
        let mut sum = 0usize;
        while let Ok(Some(at)) = cursor.next_boundary(text, 0) {
            sum = sum.wrapping_mul(31).wrapping_add(at);
        }
        sum
    });
    println!("{:<6} {:<26} {:>4}.{:03} ns a character", name, "GraphemeCursor", time / 1000, time % 1000);
}

// Long runs for which the code has to look far. The time for a character grows with the length of the run.
fn long() {
    let mut flags = String::new();
    let mut spaces = String::from("a.");
    for _ in 0..4000 {
        flags.push('\u{1F1E6}');
        spaces.push(' ');
    }
    time!("flags", flags, "graphemes, from the back", black_box(flags.as_str()).graphemes(true).rev());
    time!("flags", flags, "words, from the back", black_box(flags.as_str()).split_word_bounds().rev());
    time!("spaces", spaces, "split_sentence_bounds", black_box(spaces.as_str()).split_sentence_bounds());
}

pub fn all() {
    one("ASCII", &repeated(&ASCII));
    one("mixed", &repeated(&MIXED));
    one("emoji", &repeated(&EMOJI));
    long();
}
