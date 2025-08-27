use anyhow::Result;

/// The location information included in offline finding reports.
#[cfg_attr(feature = "std", derive(serde::Serialize))]
#[derive(PartialEq, Debug, Clone)]
pub struct Location {
    /// Latitude geographical coordinate.
    pub latitude: Coordinate,
    /// Longitude geographical coordinate.
    pub longitude: Coordinate,
    /// Degree of horizontal accuracy of the geographical coordinates.
    pub horizontal_accuracy: u8, // TODO: figure out precisely how to interpret this number.
    /// Byte encoding the status of the accessory, as included in the BLE advertisement.
    pub status: u8,
}

/// A geographical coordinate.
#[cfg_attr(feature = "std", derive(serde::Serialize))]
#[derive(PartialEq, Debug, Clone)]
pub struct Coordinate {
    /// The value of the coordinate as a floating point number
    pub float: f64,

    /// for serialization make sure we keep the raw bytes
    // TODO: This correctly should be a fixed point integer
    #[cfg_attr(feature = "std", serde(with = "hex::serde"))]
    data: [u8; 4],
}

impl Coordinate {
    /// Serialize the coordinate into FindMy's canonical 4-byte representation.
    fn to_bytes(&self) -> [u8; 4] {
        self.data
    }

    /// Returns the raw coordinate bytes as a hex string
    #[cfg(feature = "std")]
    pub fn to_hex(&self) -> std::string::String {
        hex::encode(self.data)
    }

    /// Deserialize a coordinate from FindMy's canonical 4-byte representation.
    fn from_bytes(bytes: &[u8; 4]) -> Self {
        let int = i32::from_be_bytes(*bytes);
        Self {
            float: f64::from(int) / 10_000_000.0,
            data: *bytes,
        }
    }

    /// Constructs a Coordinate from a floating point representation
    pub fn from_float(f: f64) -> Self {
        let int = (f * 10_000_000.0) as i32;
        Coordinate::from_bytes(&int.to_be_bytes())
    }
}

impl Location {
    /// Serialize the location into FindMy's canonical 10-byte representation.
    pub fn to_bytes(&self) -> [u8; 10] {
        let mut output = [0; 10];

        output[0..4].copy_from_slice(&self.latitude.to_bytes());
        output[4..8].copy_from_slice(&self.longitude.to_bytes());
        output[8] = self.horizontal_accuracy;
        output[9] = self.status;

        output
    }

    /// Attempt to deserialize the location from FindMy's canoncial 10-byte representation.
    pub fn from_bytes(bytes: &[u8; 10]) -> Result<Self> {
        let latitude =
            Coordinate::from_bytes(bytes[0..4].try_into().expect("correctly-sized slice"));
        let longitude =
            Coordinate::from_bytes(bytes[4..8].try_into().expect("correctly-sized slice"));
        let horizontal_accuracy = bytes[8];
        let status = bytes[9];

        Ok(Self {
            latitude,
            longitude,
            horizontal_accuracy,
            status,
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json;

    #[test]
    fn test_coordinate_roundtrip() {
        let coord = Coordinate::from_float(core::f64::consts::PI);
        let bytes = coord.to_bytes();

        assert_eq!(coord, Coordinate::from_bytes(&bytes));
    }

    #[test]
    fn serialization() {
        let coord = Coordinate::from_float(12.34);
        let s = serde_json::to_string(&coord).unwrap();
        assert_eq!(s, "{\"float\":12.34,\"data\":\"075aef40\"}")
    }
}
