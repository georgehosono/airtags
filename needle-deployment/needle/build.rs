// use std::env;

fn main() {
    println!("cargo:rerun-if-changed=memory.x");
    println!("cargo:rustc-link-arg-bins=--nmagic");
    println!("cargo:rustc-link-arg-bins=-Tlink.x");
    println!("cargo:rustc-link-arg-bins=-Tdefmt.x");

    // if env::var("KEY_ROTATION_PERIOD_SECONDS").is_err() {
    //     println!(
    //         "cargo::warning=KEY_ROTATION_PERIOD_SECONDS is not set. Using default for `cargo check`"
    //     );
    //     println!("cargo::rustc-env=KEY_ROTATION_PERIOD_SECONDS=5");
    // }
    // if env::var("INITIAL_KEY_MATERIAL").is_err() {
    //     println!(
    //         "cargo::warning=INITIAL_KEY_MATERIAL is not set. Using default for `cargo check`. _DO NOT_ deploy this without setting a key"
    //     );
    //     println!(
    //         "cargo::rustc-env=INITIAL_KEY_MATERIAL=0000000000000000000000000000000000000000000000000000000000000000"
    //     );
    // }
}
