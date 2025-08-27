use core::env;
use crypto_bigint::U256;
use konst::primitive::parse_u64;
use konst::result::unwrap_ctx;

pub const KEY_ROTATION_PERIOD_SECONDS: u64 =
    unwrap_ctx!(parse_u64(env!("KEY_ROTATION_PERIOD_SECONDS")));

pub const INITIAL_KEY_MATERIAL: U256 = U256::from_be_hex(env!("INITIAL_KEY_MATERIAL"));
