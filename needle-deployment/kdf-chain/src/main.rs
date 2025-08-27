use chrono::{DateTime, TimeDelta};
use clap::Parser;
use indicatif::{ProgressIterator, ProgressStyle};
use kdf_chain::KdfChain;
use std::io::Write;
use std::{fs, io};

#[derive(clap::Parser)]
#[command(version, about = "Utilities for Needle's KDF Chain")]
struct Cli {
    /// the path to the keys.csv file
    key_path: String,

    /// the path of the output CSV file
    output: String,

    /// the number of keys to genearte
    #[arg(default_value_t = 1000)]
    count: u64,
}

#[derive(Debug)]
struct Record {
    start_time: DateTime<chrono::FixedOffset>,
    seed: String,
    id: String,
}

fn main() {
    let cli = Cli::parse();

    let v = read_csv(&cli.key_path);

    let out_file = fs::File::create_new(&cli.output).unwrap();
    let mut writer = io::BufWriter::new(out_file);

    writeln!(&mut writer, "adv_time,key_hash,device_id").unwrap();
    for rec in v.iter() {
        write_hashed_keys(rec, cli.count, &mut writer);
    }
}

fn read_csv(path: &str) -> Vec<Record> {
    let mut rdr = csv::Reader::from_path(path).unwrap();

    let mut output = Vec::new();
    for res in rdr.records() {
        let record = res.unwrap();
        let v: Vec<&str> = record.iter().collect();

        let r = Record {
            start_time: DateTime::parse_from_rfc3339(v[1]).unwrap(),
            seed: v[0].to_string(),
            id: v[2].to_string(),
        };
        output.push(r);
    }

    output
}

fn write_hashed_keys(record: &Record, count: u64, output: &mut dyn io::Write) {
    let chain = KdfChain::from_be_hex(&record.seed);

    let style = ProgressStyle::with_template(
        "[{elapsed_precise}] [{wide_bar:.cyan/blue}] {pos}/{len} {msg} ({eta})",
    )
    .unwrap()
    .progress_chars("#>-");

    for (i, (_, key)) in (0..count)
        .zip(chain)
        .progress_count(count)
        .with_style(style.clone())
        .with_message("generating keys")
    {
        let time_string = (record.start_time + TimeDelta::seconds(i as i64)).to_rfc3339();
        let hash = key.hash().to_base64();
        writeln!(output, "{time_string},{hash},{}", &record.id).unwrap();
    }
}
