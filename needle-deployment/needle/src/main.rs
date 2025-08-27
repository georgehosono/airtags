#![no_std]
#![no_main]

mod broadcast;
mod consts;
mod setup;

use defmt::{info, unwrap, warn};
use embassy_executor::Spawner;
use embassy_futures::select::{Either, select};
use embassy_time::{Duration, Ticker};
use kdf_chain::KdfChain;

use defmt_rtt as _;
use panic_probe as _;

#[embassy_executor::main]
async fn main(spawner: Spawner) {
    let (sd, _) = setup::setup(spawner);

    let mut chain = KdfChain::new(consts::INITIAL_KEY_MATERIAL);

    let mut n = 0;
    let mut ticker = Ticker::every(Duration::from_secs(consts::KEY_ROTATION_PERIOD_SECONDS));
    loop {
        let mut tick = ticker.next();
        let (_, public_key) = unwrap!(chain.next());
        let adv_future = broadcast::broadcast_advertisement(sd, &public_key);

        info!("num: {}, public key: {:x}", n, public_key.0);
        n += 1;

        match select(&mut tick, adv_future).await {
            Either::First(()) => continue, // ticker expired
            Either::Second(Result::Err(err)) => warn!("error advertizing: {:?}", err),
            Either::Second(Result::Ok(())) => (),
        }
        tick.await;
    }
}
