# When AirTags Track Back

Code to reproduce 'When AirTags Track Back' (submitted to USENIX Security 2027).

- `analysis`: reproduce statistics and figures (Section 4)
- `needle-deployment`: malicious tags (Section 3.1)
  - `kdf-chain`: key generation
  - `needle`: BBC micro:bit 2 firmware
  - `offline-finding`: offline finding and find my framework
  - `retrieve-reports`: fetch reports for our tags
- `jailbreak`: observing uploads from one iPhone (Section 3.2)
  - `frida`: frida scripts to intercept and rewrite find my requests
  - `proxy`: `icloud.gateway.com` logging proxy

## License

GPL-3.0-or-later. See [`LICENSE`](LICENSE).

## Cite

Please cite as:

```bib
@inproceedings{anon_when_airtags_track_back_2026,
  title = {},
  booktitle = {},
  author = {},
  date = {},
  publisher = {},
  location = {},
  url = {},
  eventtitle = {},
  langid = {english}
}
```
