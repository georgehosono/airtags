#![no_std]

use crypto_bigint::U256;
use hkdf::{self, Hkdf};
use offline_finding::accessory::Accessory;
use offline_finding::protocol::OfflineFindingPublicKey;
use p224::SecretKey;
use sha3::Sha3_224;

#[derive(Clone, Debug)]
pub struct KdfChain {
    hkdf: Hkdf<Sha3_224>,
    offset: U256,
}

impl KdfChain {
    pub fn from_be_hex(hex: &str) -> Self {
        Self::new(U256::from_be_hex(hex))
    }

    pub fn new(seed: U256) -> Self {
        let hkdf =
            Hkdf::<Sha3_224>::from_prk(seed.to_be_bytes().as_ref()).expect("could not create hkdf");
        KdfChain {
            hkdf,
            offset: U256::ZERO,
        }
    }
}

impl Iterator for KdfChain {
    type Item = (SecretKey, OfflineFindingPublicKey);

    fn next(&mut self) -> Option<Self::Item> {
        let mut okm = [0u8; 28];
        self.hkdf
            .expand(self.offset.to_be_bytes().as_ref(), &mut okm)
            .expect("okm was too small");

        self.offset += U256::ONE;

        let secret_key = SecretKey::from_slice(&okm).expect("okm still too small");
        let pub_key = (&secret_key).into();
        Some((secret_key, pub_key))
    }

    fn nth(&mut self, n: usize) -> Option<Self::Item> {
        self.offset += U256::from(n as u64);
        self.next()
    }
}

impl Accessory for KdfChain {
    fn iter_our_keys(&self) -> impl Iterator<Item = (SecretKey, OfflineFindingPublicKey)> {
        self.clone()
    }
}

#[cfg(test)]
mod test {
    use super::*;
    use crypto_bigint::Random;
    use rand;
    use rand_core::OsRng;

    #[test]
    fn test_next_nth() {
        let mut rng = OsRng::default();

        let seed = U256::random(&mut rng);

        let mut kdf_1 = KdfChain::new(seed);
        let mut kdf_2 = KdfChain::new(seed);

        assert_eq!(kdf_1.nth(0), kdf_2.next());
    }

    #[test]
    fn test_nth() {
        let mut rng = OsRng::default();
        for _ in 0..100 {
            let seed = U256::random(&mut rng);

            let mut kdf_1 = KdfChain::new(seed);
            let mut kdf_2 = KdfChain::new(seed);

            let n: usize = rand::random::<u8>().into();

            let key_1 = kdf_1.nth(n).expect("key_1 was None");

            let mut key_2: Option<(SecretKey, OfflineFindingPublicKey)> = None;
            for _ in 0..=n {
                key_2 = kdf_2.next();
            }
            let key_2 = key_2.expect("key_2 was None");

            assert_eq!(
                key_1, key_2,
                "seed `{}` failed with n = `{}`\nkdf_1 = {:?}\nkdf_2 = {:?}",
                seed, n, kdf_1, kdf_2
            );
        }
    }
}
