use nrf_softdevice::{
    Softdevice,
    ble::{
        self, TxPower,
        advertisement_builder::{AdvertisementDataType, LegacyAdvertisementBuilder},
        peripheral::{self, AdvertiseError},
    },
};
use offline_finding::protocol::{BleAdvertisementMetadata, OfflineFindingPublicKey};

pub async fn broadcast_advertisement(
    sd: &Softdevice,
    public_key: &OfflineFindingPublicKey,
) -> Result<(), AdvertiseError> {
    let config = peripheral::Config {
        tx_power: TxPower::Minus40dBm,
        ..Default::default()
    };

    let mut ble_addr_le = public_key.to_ble_address_bytes_be();
    ble_addr_le.reverse();

    ble::set_address(
        sd,
        &ble::Address::new(ble::AddressType::Public, ble_addr_le),
    );

    let adv_data = LegacyAdvertisementBuilder::new()
        .raw(
            AdvertisementDataType::MANUFACTURER_SPECIFIC_DATA,
            &public_key.to_ble_advertisement_data(BleAdvertisementMetadata { status: 0, hint: 0 }),
        )
        .build();
    defmt::debug_assert_eq!(adv_data[0], 30, "adv_data was not 30 bytes");
    defmt::debug_assert_eq!(
        adv_data[1],
        0xff,
        "LegacyAdvertisementBuider did not set manufacturer data correctly"
    );

    let adv = peripheral::NonconnectableAdvertisement::NonscannableUndirected {
        adv_data: &adv_data,
    };

    peripheral::advertise(sd, adv, &config).await
}
