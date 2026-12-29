# Other people's work in Plancia

| What | Where | Licence |
| --- | --- | --- |
| [PS5 payload SDK](https://github.com/ps5-payload-dev/sdk) | linked into the ELF, not in this repository | GPL-3.0-or-later |
| [Mbed TLS 3.6.8](https://github.com/Mbed-TLS/mbedtls) | downloaded by `build.sh`, linked into the ELF | Apache-2.0 or GPL-2.0-or-later |
| [zlib 1.4](https://github.com/madler/zlib) | downloaded by `build.sh`, linked into the ELF | zlib |
| [stb_image](https://github.com/nothings/stb) | `terzi/stb_image.h` | MIT or public domain, see `terzi/LICENSE` |
| [TweetNaCl](https://tweetnacl.cr.yp.to) | `src/firma.c` follows its arithmetic | public domain |
| Mozilla's list of certificate authorities, from [curl](https://curl.se/docs/caextract.html) | `terzi/cacert.pem` | MPL-2.0 |
| [Mona Sans](https://github.com/github/mona-sans) and [Hubot Sans](https://github.com/github/hubot-sans), reduced and renamed | `web/*.woff2` | OFL-1.1, see `OFL-1.1-fonts.txt` |

Read while Plancia runs, not included here:

- the app catalogue of [ProsperoStore](https://prosperostore.net) ([source](https://github.com/darkxex/ps5-homebrew-catalog), GPL-3.0), used through its public address;
- the payload list of the user's own [Payload Manager](https://github.com/itsPLK/ps5-payload-manager).

The empty game cases are drawn by `web/custodie.py`. The Plancia icon is original.
