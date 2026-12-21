// Copyright 2026 The unicode-segmentation-rattle Authors
// SPDX-License-Identifier: GPL-3.0-only

// Runs Unicode's own tests, from the folder that the first argument names. With a second argument, it also compares this
// library's answers with that file, which tests/oracle wrote with the Rust crate.

mod cases;

use unicode_segmentation::UnicodeSegmentation;

fn read(path: &str) -> String {
    match std::fs::read_to_string(path) {
        Ok(data) => data,
        Err(error) => {
            println!("can't read {}: {}", path, error);
            std::process::exit(2);
        }
    }
}

struct Count {
    passed: u64,
    failed: u64,
}

impl Count {
    fn add(&mut self, is_right: bool, line: &str) {
        if is_right {
            self.passed += 1;
        } else {
            self.failed += 1;
            if self.failed <= 20 {
                println!("wrong: {}", line);
            }
        }
    }
}

/// Runs one of Unicode's files. In a line, each character is in hexadecimal, and has U+00F7 before it for a break or
/// U+00D7 for none.
fn unicode(folder: &str, name: &str, count: &mut Count) {
    let data = read(&format!("{}/{}BreakTest.txt", folder, name));
    let before = count.passed + count.failed;
    for line in data.as_str().lines() {
        let test = line.split('#').next().unwrap();
        if test.trim().is_empty() {
            continue;
        }
        let mut text = String::new();
        let mut breaks: Vec<usize> = Vec::new();
        for part in test.split_whitespace() {
            if part == "\u{F7}" {
                breaks.push(text.len());
            } else if part != "\u{D7}" {
                text.push(char::from_u32(u32::from_str_radix(part, 16).unwrap()).unwrap());
            }
        }
        let text = text.as_str();
        let mut front: Vec<usize> = Vec::new();
        let mut back: Vec<usize> = Vec::new();
        if name == "Grapheme" {
            for (at, _) in text.grapheme_indices(true) {
                front.push(at);
            }
            for (at, _) in text.grapheme_indices(true).rev() {
                back.push(at);
            }
        } else if name == "Word" {
            for (at, _) in text.split_word_bound_indices() {
                front.push(at);
            }
            for (at, _) in text.split_word_bound_indices().rev() {
                back.push(at);
            }
        } else {
            for (at, _) in text.split_sentence_bound_indices() {
                front.push(at);
                back.insert(0, at);
            }
        }
        front.push(text.len());
        back.insert(0, text.len());
        back.reverse();
        count.add(front == breaks && back == breaks, line);
    }
    println!("{}BreakTest.txt: {} tests", name, count.passed + count.failed - before);
}

fn main() {
    let folder = match std::env::args().nth(1) {
        Some(folder) => folder,
        None => {
            println!("name the folder with Unicode's tests, and then the file that tests/oracle wrote, if you have it");
            std::process::exit(2);
        }
    };
    let mut count = Count { passed: 0, failed: 0 };
    for name in ["Grapheme", "Word", "Sentence"] {
        unicode(&folder, name, &mut count);
    }
    if let Some(path) = std::env::args().nth(2) {
        let data = read(&path);
        let mut lines = data.as_str().lines();
        let before = count.passed + count.failed;
        let mut known = 0u64;
        cases::all(&mut |kind, line| {
            let theirs = lines.next().unwrap_or("(nothing)");
            let ours = format!("{} {}", kind, line);
            if kind == 'b' {
                // Here the words from the back have to be those from the front. In the crate, they sometimes are not.
                if theirs.ends_with(" others from the back") {
                    known += 1;
                }
                count.add(ours.ends_with(" same"), &ours);
            } else {
                count.add(ours == theirs, &ours);
            }
        });
        count.add(lines.next().is_none(), "the file has more lines");
        println!("the Rust crate: {} answers compared", count.passed + count.failed - before);
        println!("for {} texts, the crate's words from the back differ from its own from the front", known);
    }
    println!("{} passed, {} failed", count.passed, count.failed);
    if count.failed > 0 {
        std::process::exit(1);
    }
}
