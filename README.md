# immich-offline-presentation

Download an Immich album to a local folder for **offline viewing** — no
Immich server, no internet required after download. Useful for showing
photos to family members who don't have internet at home.

- Sorts photos **chronologically** (oldest first, prefixed `0001_`, `0002_`, …).
- Downloads originals (photos + videos, full quality).
- Generates a static `index.html` lightbox gallery — grid view,
  arrow-key navigation, fullscreen, inline video playback.
- Idempotent: re-running resumes interrupted downloads.
- Pure Python 3 standard library — no `pip install` needed.

Tested against **Immich v2.7.4**. Should work on nearby versions as long
as `GET /api/albums`, `GET /api/albums/{id}`, and
`GET /api/assets/{id}/original` are available.

## Setup

1. In Immich UI: **Account Settings → API Keys → New API Key**, grant
   `album.read` + `asset.read`.
2. **Create a `.env` file** next to `download_album.py` by copying (or
   renaming) `.env.example` to `.env`, then fill in your server URL and
   API key:

   ```sh
   cp .env.example .env
   # then edit .env and set IMMICH_URL and IMMICH_API_KEY
   ```

   Without a `.env` file in the script directory the script will exit
   with `Missing IMMICH_URL or IMMICH_API_KEY`.

## Usage

### Interactive (recommended)

Double-click **`Download Album.command`** in Finder, or run with no
arguments:

```sh
python3 download_album.py
```

It will:

1. Ask for an album name (any substring, case-insensitive).
2. Show all matching albums in a numbered menu.
3. Auto-select if only one album matches.
4. Download to `./downloads/<Album Name>/`.
5. Wait for **Enter** before closing — works on both success and errors,
   so you can read the result.

Blank search lists every album you can see.

#### Custom icon for the launcher

Select `Download Album.command` in Finder → **⌘I** → drag an image (PNG,
JPEG, or another file with the icon you want) onto the small icon at the
top-left of the Info window. macOS stores the icon in Finder metadata —
no extra file is needed.

### Scripted / power-user

List available albums:

```sh
python3 download_album.py --list-albums
```

Download a specific album by UUID:

```sh
python3 download_album.py --album-id <uuid>
```

This creates `./downloads/<Album Name>/` containing the chronologically
numbered media files plus an `index.html` gallery.

### Options

- `--out <dir>` — parent directory for the album folder (default `./downloads`)
- `--no-videos` — skip videos
- `--dry-run` — print planned files without downloading

## Viewing offline

Double-click `index.html` inside the album folder. **Use Safari** if the
album contains HEIC photos — Chrome and Firefox can't render HEIC natively.

In the gallery:

- Click any thumbnail to open the lightbox.
- Arrow keys (`←` / `→` or `↑` / `↓`) navigate between items.
- `F` toggles fullscreen.
- `Esc` closes the lightbox.
- Videos play inline with native controls.

Works fully offline once downloaded — no connection to the Immich server
is needed.

### Alternatives on macOS

- **Finder Slideshow**: select all files → spacebar → slideshow icon.
- **Preview**: open the first file → `View → Slide Show` (⌘⇧F).

## License

See `LICENSE`.
