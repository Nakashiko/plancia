# Versions service (optional)

Plancia itself never contacts Sony. This small server does it instead: given the version file named by a game, it answers with the latest published version. For payloads it looks at Payload Manager's public list and the authors' GitHub pages.

Run it on a computer or server you control, never on the console: `python3 fonte.py 0.0.0.0 9191`. Then build Plancia with its address: `./build.sh http://<address>:9191`.

It keeps no log of who asks or what they ask. `plancia-versioni.service` runs it isolated under systemd. `note.json` can hold release notes, `icone.json` payload icons, `programmi.json` the GitHub page of payloads missing from the public list.
