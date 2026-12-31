# Plancia

Your PS5's bridge: one page to see what is on the console, free up space, manage files, install homebrew and understand crashes. Plancia is a payload for PS5 consoles that already run homebrew. You use it from the TV with the controller, or from a phone or computer on the same network.

English and Italian. *[Leggimi in italiano](docs/LEGGIMI.it.md)*

If Plancia is useful to you, a star helps other PS5 owners find it. Plancia is free and stays that way; if you would like to support it, you can [donate with PayPal](https://paypal.me/nakashiko).

![The start page, with the games opened last](docs/status.png)

## What it does

- **Home**: the games and apps you opened last, with their own artwork filling the screen, what is running and what needs attention. On the TV, a QR code opens Plancia on your phone.
- **Space**: every game and app with its real size, including add-ons and the space the PS5 sets aside for it. See what has been idle for months, select several titles to know how much they would free, and remove them one at a time, each after confirming.
- **Files**: a file manager for internal storage and drives, with copy, move, rename and delete. Search by name through every subfolder, sort by type, and look at pictures and text files without downloading them. From a phone or computer you can also send and receive files; interrupted transfers resume.
- **Download**: one list with the apps of the [ProsperoStore](https://prosperostore.net) community catalogue and the payloads offered by Payload Manager. You can also paste the link of a GitHub project or a file. Downloads queue up, resume after a power cut and are checked against the author's SHA-256 when there is one.
- **Versions**: one list for games, homebrew apps and payloads, wherever they came from, with the version you really have. For homebrew, open Download once and Plancia compares it with the community catalogue. If a payload is an installer that has not been run yet, it says so. If you updated a payload but the previous copy is still the one running, it tells you, and it can restart nanoDNS, ShadowMountPlus, zftpd and itself, then check that it worked.
- **Diagnosis**: the console's recent errors day by day, explained in plain words. See which games crashed and when, across the whole error log, whether it began or stopped after an update, and download a report to ask for help: games are numbered unless you choose to name them, and accounts, network addresses and times stay out.

| Space | Diagnosis |
| --- | --- |
| ![How the space is used](docs/space.png) | ![The errors of the last 30 days](docs/diagnosis.png) |

![The app catalogue](docs/download.png)

On a phone, the sections are at the bottom, like in an app. The bell opens Versions and Diagnosis; the gear has the language, the light theme, the star and donations.

![Home, Space and Diagnosis on a phone](docs/phone.png)

The pictures use invented games. The apps in the catalogue are real.

## Install

You need a PS5 that already runs homebrew, with an ELF loader. Plancia has been tested on **one console, on firmware 14.42**. One person reported that an earlier version also works on 14.10. Other firmware versions may work, but nobody has confirmed them yet.

**With Payload Manager.** Open *Settings → Manage Sources → Add Source* and paste:

```
https://raw.githubusercontent.com/Nakashiko/plancia/main/payloads.json
```

Plancia then shows up in the catalogue, with its updates.

**By hand.** Download the `.elf` from [Releases](https://github.com/Nakashiko/plancia/releases) and send it to your ELF loader, or upload it in Payload Manager.

When it starts, Plancia opens on the TV. From other devices, go to `http://<your PS5's address>:9190`.

To install apps from the catalogue, and to remove games, [ShadowMountPlus](https://github.com/drakmor/ShadowMountPlus) must be running.

## Good to know before you use it

- **It can delete things.** Removing a game or a file is permanent. Plancia asks first, and from another device it also asks for a code shown on the TV.
- **The code protects Plancia, not your console.** Payload Manager, FTP servers and ELF loaders on the same network have no password. Use them only on a network you trust.
- **It adds one icon** to Media the first time it starts. If you delete it, it does not come back on its own. Its own notes are in `/data/plancia`, including the version of each game, so it can tell when one changes.
- **It does not start by itself.** Add it to your autoloader if you want that.
- **It never touches** system files, licences, accounts or the contents of your saves.
- **It is not a game store.** It does not list or install commercial games, and it leaves out catalogues, torrent and debrid tools made for that. It does not install PKG files.
- Apps in the catalogue are made by other people. Plancia checks the catalogue's signature and each file's SHA-256, which proves the file is the listed one, not that it is safe.

## What goes over the Internet

What you ask for in Download: the catalogue, its icons, GitHub, and the files you choose.

One thing happens by itself: when you open Plancia, once a day at most, it asks GitHub whether a new version of Plancia is out. You can turn this off in Home, under Console.

Sites see your IP address, as with any browser; Plancia's own requests are identified as `Plancia/<version>`. There is no telemetry: nothing about you, your console or your games is sent.

The comparison with the latest official version of your games is **off** in the released file. It needs a small server of your own: see [`servizio/`](servizio) and build with its address.

## Build

On Linux or WSL, with `clang-18`, `lld-18`, `gcc`, `python3`, `curl` and the [PS5 payload SDK](https://github.com/ps5-payload-dev/sdk) (commit `dfcd88c` or later for firmware 14.42):

```
export PS5_PAYLOAD_SDK=/opt/ps5-payload-sdk
./build.sh
```

You get `out/plancia.elf` and `out/plancia-pc`, the same program for the PC, used by the tests in `prove/`: `./test.sh module` checks the program, `./test.sh pages` checks the page in a browser. zlib and Mbed TLS are downloaded from their authors and checked.

Code comments are in Italian; [`docs/struttura.it.md`](docs/struttura.it.md) explains every file.

## Licence

GPL-3.0-or-later, see [LICENSE](LICENSE). Other people's work inside Plancia is listed in [licenses/THIRD-PARTY.md](licenses/THIRD-PARTY.md).

Plancia is not affiliated with or endorsed by Sony Interactive Entertainment. PlayStation and PS5 are trademarks of their owner. It comes with no warranty: you use it at your own risk.
