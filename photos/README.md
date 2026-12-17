# Photos (placeholder)

This folder is intentionally empty. Add real photos of the build here once they have been cleaned; do not use stock or generated images.

## What to shoot

1. Overview of the shelf or rack with everything powered on (wide shot).
2. The unified-memory inference node, with its cooling and cabling visible.
3. The storage node's drive bays with the eight data drives installed.
4. The out-of-band shelf: IP-KVM, power supervisor and UPS units.
5. One close-up of cable management, which shows care better than a spec sheet.

## Clean every photo before committing

- **Strip EXIF** (GPS location, camera serial, timestamps). For example: `exiftool -all= -overwrite_original photo.jpg`, then check with `exiftool photo.jpg`.
- **Blur or crop** labels, serial numbers, MAC stickers, asset tags, QR codes, Wi-Fi or admin-login stickers and any screen showing an address or hostname.
- Check the background: mail, whiteboards, family photos and windows with a recognisable view.
- Re-save at about 1600 px wide as JPEG or PNG; name files by subject (`storage-node-bays.jpg`), not by device or location.
- Keep unedited originals out of the repo (`photos/raw/` and `photos/originals/` are git-ignored).

## Captions

Describe what the reader sees and why it matters, in one line, with no model-specific identifiers beyond what the inventory already lists.
