# Deploying Malicious Tags

This directory includes code for creating malicious tags and downloading reports for them.
In order to run this code, you will need the following:

## Software
  - Rust 1.88 or higher <https://www.rust-lang.org/tools/install>
  - probe-rs <https://probe.rs/>
  - just <https://github.com/casey/just>
  - openssl <https://www.openssl.org/>
  - FindMy.py <https://github.com/malmeloo/FindMy.py/>
  - omnisette-server <https://github.com/SideStore/omnisette-server>
  - Nordic Semiconductor SoftDevice S140 7.3.0 <https://www.nordicsemi.com/Products/Development-software/S140/Download>

## Hardware
  - A BBC micro:bit v2 <https://microbit.org/>

## Instructions to flash the micro:bit
  - Install Rust, probe-rs, and just
  - Download the Nordic Semiconductor SoftDevice and place the file `s140_nrf52_7.3.0_softdevice.hex` in the `needle` directory.
  - Connect the micro:bit to your computer over USB.
  - Run `just deploy-needle`.
    This will generate a new private key and flash the firmware to the micro:bit.
  - To confirm that it is working run `probe-rs run --chip nRF52833_xxAA --protocol swd needle/target/thumbv7em-none-eabihf/release/needle`.\
    You should see log messages with the bytes of the current advertisement key.

## Instructions to retrieve reports
  - Create a new Apple ID.
    While we have not yet seen Apple take any moderation action against Apple IDs that request large number of reports, we still recommend that you do _not_ use your own account for retrieving reports.
    Make sure
  - Download FindMy.py <https://github.com/malmeloo/FindMy.py/>
  - Run ``
