// Copyright 2026 The unicode-segmentation-rattle Authors
// SPDX-License-Identifier: GPL-3.0-only

// Writes the answers of the Rust crate to the file that the argument names.

#[path = "../../vector_test/src/cases.rs"]
mod cases;

use std::io::Write;

fn main() {
    let path = std::env::args().nth(1).expect("the argument is the file to write");
    if let Some(folder) = std::path::Path::new(&path).parent() {
        std::fs::create_dir_all(folder).unwrap();
    }
    let mut out = std::io::BufWriter::new(std::fs::File::create(&path).unwrap());
    let mut count = 0;
    cases::all(&mut |kind, line| {
        writeln!(out, "{kind} {line}").unwrap();
        count += 1;
    });
    out.flush().unwrap();
    println!("{count} answers");
}
