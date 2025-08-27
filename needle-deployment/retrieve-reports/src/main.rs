use anyhow::Result;
use chrono::{self, DateTime, Utc};
use clap::Parser;
use color_eyre::eyre::eyre;
use crypto_bigint::U256;
use geojson::{Feature, FeatureCollection, JsonObject};
use geojson::{GeoJson, Geometry, JsonValue, Value};
use indicatif::{ProgressBar, ProgressIterator, ProgressStyle};
use kdf_chain::KdfChain;
use offline_finding::protocol::ReportPayloadAsReceived;
use offline_finding::server::{AppleReportResponse, AppleReportsServer, RemoteAnisetteProvider};
use p224::SecretKey;
use std::{
    fs::File,
    io::{self, Write},
};
use tokio::sync::Semaphore;
use tracing_subscriber::FmtSubscriber;

#[derive(clap::Parser)]
#[command(version, about = "Retrieve FindMy reports", long_about = None)]
struct Cli {
    /// The starting seed to run HKDF on
    seed: String,

    /// The number of keys to fetch
    count: usize,

    /// The starting key number to fetch
    #[arg(default_value_t = 0)]
    start: usize,

    /// The time at advertising started
    #[arg(long)]
    start_time: Option<String>,

    /// The file to write output to (default stdout)
    #[arg(short, long)]
    output: Option<String>,

    /// The identifier to tag reports with
    #[arg(long)]
    identifier: Option<String>,
}

#[tokio::main]
async fn main() -> color_eyre::Result<()> {
    color_eyre::install()?;
    tracing::subscriber::set_global_default(FmtSubscriber::default())?;

    rlimit::increase_nofile_limit(5000)?;

    let mut cli = Cli::parse();

    if let Some(ref dt) = cli.start_time {
        let start = DateTime::parse_from_rfc3339(dt)?.to_utc();
        let now = Utc::now();
        let duration = now - start;
        let num_keys = duration.num_seconds();
        cli.count = num_keys.try_into()?;
    }
    let cli = cli;

    let key = U256::from_be_hex(&cli.seed);

    let chain = KdfChain::new(key);
    let mut chain = chain.skip(cli.start);

    // Start time not recorded
    // let timestamp: usize = 0;

    let mut seckey_vec = Vec::<SecretKey>::new();

    let style = ProgressStyle::with_template(
        "[{elapsed_precise}] [{wide_bar:.cyan/blue}] {pos}/{len} {msg} ({eta})",
    )
    .unwrap()
    .progress_chars("#>-");
    for _ in (0..cli.count)
        .progress_with_style(style.clone())
        .with_message("generating keys")
    {
        let (sk, _) = chain.next().ok_or(eyre!("KDF Chain ended"))?;
        seckey_vec.push(sk);
    }

    let key_chunks = seckey_vec.chunks(1).collect::<Vec<_>>();

    let mut tasks = tokio::task::JoinSet::new();
    for chunk in key_chunks {
        let chunk = chunk.iter().map(Clone::clone).collect();
        tasks.spawn(async move { fetch_reports(chunk).await });
    }

    let outfile: Box<dyn Write> = match cli.output {
        Some(f) => Box::new(File::create(f)?),
        None => Box::new(io::stdout()),
    };

    let id = match cli.identifier {
        Some(s) => s,
        None => "no_identifier".to_string(),
    };

    let mut collection = FeatureCollection::default();
    let mut metadata = JsonObject::new();
    metadata.insert("date_retrieved".to_string(), Utc::now().to_rfc3339().into());
    metadata.insert("adv_start_time".to_string(), cli.start_time.into());
    metadata.insert("num_keys".to_string(), cli.count.into());
    collection.foreign_members = Some(metadata);

    let bar = ProgressBar::new(tasks.len() as u64)
        .with_style(style.clone())
        .with_message("getting reports");
    bar.tick();
    while let Some(res) = tasks.join_next().await {
        if let Ok(Ok(v)) = res {
            for report in v {
                let mut json_props: JsonObject =
                    serde_json::from_str(&serde_json::to_string(&report)?)?;
                json_props.insert("device_id".to_string(), JsonValue::String(id.clone()));
                let loc = &report.payload.location;
                collection.features.push(Feature {
                    bbox: None,
                    geometry: Some(Geometry::new(Value::Point(vec![
                        loc.longitude.float,
                        loc.latitude.float,
                    ]))),
                    id: None,
                    properties: Some(json_props),
                    foreign_members: None,
                });
            }
        }
        bar.inc(1);
    }

    eprintln!(
        "queried {} keys. got {} reports",
        cli.count,
        collection.features.len()
    );

    serde_json::to_writer_pretty(outfile, &GeoJson::from(collection).to_json_value())?;

    Ok(())
}

static REQUEST_LIMIT: Semaphore = Semaphore::const_new(256);
async fn fetch_reports(
    ephemeral_private_keys: Vec<SecretKey>,
) -> Result<Vec<AppleReportResponse<ReportPayloadAsReceived>>> {
    let _permit = REQUEST_LIMIT.acquire().await.unwrap();

    let anisette_provider = RemoteAnisetteProvider::new("http://localhost:6969");
    let mut server = AppleReportsServer::new(anisette_provider);

    let reports = server
        .fetch_and_decrypt_reports(&ephemeral_private_keys)
        .await;

    if let Err(e) = &reports {
        dbg!(e);
    };

    reports
}
