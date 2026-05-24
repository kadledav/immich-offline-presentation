#!/usr/bin/env python3
"""Download an Immich album to a local folder with album order preserved via numeric prefix."""

import argparse
import json
import os
import sys
import traceback
import urllib.error
import urllib.request
from pathlib import Path

CHUNK = 1 << 16  # 64 KiB

GALLERY_HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__ALBUM_NAME__</title>
<style>
  *{margin:0;padding:0;box-sizing:border-box}
  body{background:#111;color:#eee;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif}
  header{padding:.4rem .9rem;border-bottom:1px solid #2a2a2a;position:sticky;top:0;background:#111;z-index:10;display:flex;align-items:baseline;gap:1rem;flex-wrap:wrap}
  header h1{font-size:.9rem;font-weight:500}
  header p{color:#777;font-size:.72rem}
  .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:3px;padding:3px}
  .item{aspect-ratio:1;background:#1a1a1a;cursor:pointer;position:relative;overflow:hidden}
  .item img,.item video{width:100%;height:100%;object-fit:cover;display:block}
  .badge{position:absolute;top:6px;left:6px;background:rgba(0,0,0,.75);padding:2px 7px;font-size:.72rem;border-radius:3px;font-variant-numeric:tabular-nums}
  .video-icon{position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);width:48px;height:48px;background:rgba(0,0,0,.65);border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:18px;pointer-events:none}
  .viewer{position:fixed;inset:0;background:#000;display:none;z-index:100;flex-direction:column}
  .viewer.open{display:flex}
  .viewer-header{display:flex;justify-content:space-between;align-items:center;padding:.2rem .6rem;background:rgba(0,0,0,.85);color:#eee;gap:.6rem;min-height:0}
  .viewer-counter{font-variant-numeric:tabular-nums;font-size:.75rem}
  .viewer-name{color:#888;font-size:.7rem;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;flex:1;text-align:center}
  .viewer-actions{display:flex;gap:.3rem}
  .vbtn{background:none;border:1px solid #3a3a3a;color:#eee;padding:.15rem .45rem;cursor:pointer;border-radius:3px;font-size:.72rem;line-height:1.2}
  .vbtn:hover{background:#222;border-color:#555}
  .viewer-stage{flex:1;display:flex;align-items:center;justify-content:center;overflow:hidden;position:relative}
  .viewer-stage img,.viewer-stage video{max-width:100%;max-height:100%;object-fit:contain}
  .nav-btn{position:absolute;top:50%;transform:translateY(-50%);background:rgba(0,0,0,.4);border:none;color:#eee;width:54px;height:54px;font-size:30px;cursor:pointer;border-radius:50%;display:flex;align-items:center;justify-content:center;line-height:1}
  .nav-btn:hover{background:rgba(0,0,0,.85)}
  .nav-prev{left:1.25rem}
  .nav-next{right:1.25rem}
</style>
</head>
<body>
<header>
  <h1>__ALBUM_NAME__</h1>
  <p>__COUNT__ items · click to open · arrows = prev/next · F = fullscreen · ESC = close</p>
</header>
<div class="grid" id="grid"></div>
<div class="viewer" id="viewer" tabindex="0">
  <div class="viewer-header">
    <div class="viewer-counter" id="counter"></div>
    <div class="viewer-name" id="vname"></div>
    <div class="viewer-actions">
      <button class="vbtn" id="fsbtn">Fullscreen (F)</button>
      <button class="vbtn" id="closebtn">Close (ESC)</button>
    </div>
  </div>
  <div class="viewer-stage" id="stage">
    <button class="nav-btn nav-prev" id="prev" aria-label="Previous">‹</button>
    <button class="nav-btn nav-next" id="next" aria-label="Next">›</button>
  </div>
</div>
<script>
const items = __ITEMS_JSON__;
const grid = document.getElementById('grid');
const viewer = document.getElementById('viewer');
const stage = document.getElementById('stage');
const counter = document.getElementById('counter');
const vname = document.getElementById('vname');
let current = 0;
items.forEach((it, i) => {
  const el = document.createElement('div');
  el.className = 'item';
  if (it.type === 'VIDEO') {
    el.innerHTML = `<video src="${it.file}" preload="metadata" muted playsinline></video><div class="video-icon">▶</div><div class="badge">${i+1}</div>`;
  } else {
    el.innerHTML = `<img src="${it.file}" loading="lazy" alt=""><div class="badge">${i+1}</div>`;
  }
  el.addEventListener('click', () => openAt(i));
  grid.appendChild(el);
});
function openAt(i) { current = i; render(); viewer.classList.add('open'); document.body.style.overflow = 'hidden'; viewer.focus(); }
function closeViewer() {
  viewer.classList.remove('open');
  document.body.style.overflow = '';
  const m = stage.querySelector('.media'); if (m) m.remove();
  if (document.fullscreenElement) document.exitFullscreen();
}
function show(i) { current = (i + items.length) % items.length; render(); }
function render() {
  const old = stage.querySelector('.media'); if (old) old.remove();
  const it = items[current];
  let el;
  if (it.type === 'VIDEO') {
    el = document.createElement('video');
    el.src = it.file; el.controls = true; el.autoplay = true; el.playsInline = true;
  } else {
    el = document.createElement('img'); el.src = it.file; el.alt = '';
  }
  el.className = 'media';
  stage.insertBefore(el, stage.firstChild);
  counter.textContent = `${current + 1} / ${items.length}`;
  vname.textContent = it.original || it.file;
}
function toggleFs() {
  if (document.fullscreenElement) document.exitFullscreen();
  else viewer.requestFullscreen();
}
document.getElementById('closebtn').addEventListener('click', closeViewer);
document.getElementById('fsbtn').addEventListener('click', toggleFs);
document.getElementById('prev').addEventListener('click', e => { e.stopPropagation(); show(current - 1); });
document.getElementById('next').addEventListener('click', e => { e.stopPropagation(); show(current + 1); });
document.addEventListener('keydown', e => {
  if (!viewer.classList.contains('open')) return;
  if (e.key === 'Escape') closeViewer();
  else if (e.key === 'ArrowRight' || e.key === 'ArrowDown' || e.key === ' ') { e.preventDefault(); show(current + 1); }
  else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') { e.preventDefault(); show(current - 1); }
  else if (e.key === 'f' || e.key === 'F') toggleFs();
});
</script>
</body>
</html>
"""


def write_gallery(out_dir: Path, album_name: str, items: list) -> None:
    html = (
        GALLERY_HTML
        .replace("__ALBUM_NAME__", html_escape(album_name))
        .replace("__COUNT__", str(len(items)))
        .replace("__ITEMS_JSON__", json.dumps(items, ensure_ascii=False))
    )
    (out_dir / "index.html").write_text(html, encoding="utf-8")


def html_escape(s: str) -> str:
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def load_env(env_path: Path) -> dict:
    env = {}
    if not env_path.exists():
        return env
    for line in env_path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        env[key.strip()] = value.strip().strip('"').strip("'")
    return env


def api_get_json(base_url: str, api_key: str, path: str):
    url = base_url.rstrip("/") + path
    req = urllib.request.Request(
        url,
        headers={"x-api-key": api_key, "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        msg = f"HTTP {e.code} for {path}: {e.reason}"
        if e.code == 401:
            msg += "\nAPI key may be invalid or missing album.read / asset.read permission."
        sys.exit(msg)
    except urllib.error.URLError as e:
        sys.exit(f"Failed to connect to {url}: {e.reason}")


def list_albums(base_url: str, api_key: str) -> None:
    albums = api_get_json(base_url, api_key, "/api/albums")
    if not albums:
        print("This API key sees no albums.")
        return
    print(f"{'ID':<38}  {'Assets':>6}  Name")
    print("-" * 70)
    for a in albums:
        print(
            f"{a['id']:<38}  {a.get('assetCount', '?'):>6}  {a.get('albumName', '')}"
        )


def pick_album_interactive(base_url: str, api_key: str) -> dict:
    """Prompt the user for a search string, show matches, return chosen album dict."""
    albums = api_get_json(base_url, api_key, "/api/albums")
    if not albums:
        sys.exit("This API key sees no albums.")

    while True:
        query = input("Search album name (blank = list all): ").strip()
        ql = query.lower()
        matches = [
            a for a in albums
            if not ql or ql in (a.get("albumName") or "").lower()
        ]

        if not matches:
            print(f"No albums match '{query}'. Try again.\n")
            continue

        if len(matches) == 1:
            chosen = matches[0]
            print(f"One match: {chosen.get('albumName')}\n")
            return chosen

        print()
        print(f"{len(matches)} matches:")
        width = len(str(len(matches)))
        for i, a in enumerate(matches, 1):
            name = a.get("albumName", "?")
            count = a.get("assetCount", "?")
            print(f"  [{i:>{width}}] {name}  ({count} assets)")
        print()

        while True:
            choice = input("Pick a number (blank = search again): ").strip()
            if not choice:
                print()
                break  # back to outer search loop
            try:
                idx = int(choice)
            except ValueError:
                print("Not a number, try again.")
                continue
            if 1 <= idx <= len(matches):
                return matches[idx - 1]
            print(f"Out of range (1..{len(matches)}), try again.")


def sanitize_filename(name: str) -> str:
    for ch in '/\\:*?"<>|':
        name = name.replace(ch, "_")
    name = name.strip().strip(".")  # strip leading/trailing dots and spaces (Win/macOS)
    return name or "asset"


def download_asset(base_url: str, api_key: str, asset_id: str, dest: Path) -> str:
    """Return 'downloaded', 'skipped', or raise."""
    url = base_url.rstrip("/") + f"/api/assets/{asset_id}/original"
    req = urllib.request.Request(url, headers={"x-api-key": api_key})
    tmp = dest.with_suffix(dest.suffix + ".part")
    with urllib.request.urlopen(req) as resp:
        expected = resp.headers.get("Content-Length")
        if dest.exists() and expected is not None and dest.stat().st_size == int(expected):
            return "skipped"
        try:
            with tmp.open("wb") as f:
                while True:
                    chunk = resp.read(CHUNK)
                    if not chunk:
                        break
                    f.write(chunk)
            tmp.replace(dest)
            return "downloaded"
        except BaseException:
            if tmp.exists():
                tmp.unlink()
            raise


def download_album(
    base_url: str,
    api_key: str,
    album_id: str,
    out_parent: Path,
    include_videos: bool,
    dry_run: bool,
) -> None:
    album = api_get_json(base_url, api_key, f"/api/albums/{album_id}")
    album_name = album.get("albumName") or f"album-{album_id}"
    out_dir = out_parent / sanitize_filename(album_name)
    assets = album.get("assets") or []
    if not include_videos:
        assets = [a for a in assets if a.get("type") != "VIDEO"]

    # Sort chronologically: oldest -> 0001, newest -> highest number.
    # Stable key with fallbacks for missing dates.
    assets.sort(
        key=lambda a: (
            a.get("fileCreatedAt") or a.get("localDateTime") or "",
            a.get("id") or "",
        )
    )

    total = len(assets)
    if total == 0:
        print("Album has no assets to download.")
        return

    out_dir.mkdir(parents=True, exist_ok=True)
    if not dry_run:
        (out_dir / "album.json").write_text(
            json.dumps(album, indent=2, ensure_ascii=False)
        )

    pad = max(4, len(str(total)))
    width = len(str(total))

    print(f"Album:    {album.get('albumName', '?')}")
    print(f"Assets:   {total} (sorted oldest to newest)")
    print(f"Output:   {out_dir}")
    print()

    downloaded = skipped = failed = 0
    gallery_items: list = []
    for idx, asset in enumerate(assets, start=1):
        original = sanitize_filename(asset.get("originalFileName") or asset["id"])
        filename = f"{str(idx).zfill(pad)}_{original}"
        dest = out_dir / filename
        progress = f"[{idx:>{width}}/{total}]"
        asset_type = asset.get("type", "IMAGE")

        if dry_run:
            print(f"{progress} {filename}")
            gallery_items.append({"file": filename, "type": asset_type, "original": original})
            continue

        try:
            status = download_asset(base_url, api_key, asset["id"], dest)
            if status == "downloaded":
                size_mb = dest.stat().st_size / (1024 * 1024)
                print(f"{progress} {filename} ... {size_mb:.1f} MB")
                downloaded += 1
            else:
                print(f"{progress} {filename} ... skipped (exists)")
                skipped += 1
            gallery_items.append({"file": filename, "type": asset_type, "original": original})
        except Exception as e:
            print(f"{progress} {filename} ... ERROR: {e}", file=sys.stderr)
            failed += 1

    if not dry_run and gallery_items:
        write_gallery(out_dir, album.get("albumName") or "Album", gallery_items)
        print()
        print(f"Gallery: {out_dir / 'index.html'}")

    print()
    print(f"Done. Downloaded: {downloaded}, skipped: {skipped}, errors: {failed}")
    if failed:
        sys.exit(2)


def run(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Download an Immich album with album order preserved via numeric prefix.",
    )
    parser.add_argument("--album-id", help="UUID of the album to download.")
    parser.add_argument(
        "--out",
        default="./downloads",
        help="Parent directory; an album-named subfolder is created inside "
             "(default: ./downloads).",
    )
    parser.add_argument(
        "--list-albums",
        action="store_true",
        help="List available albums and exit.",
    )
    parser.add_argument(
        "--no-videos",
        dest="include_videos",
        action="store_false",
        help="Skip videos, download photos only.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print planned files without downloading.",
    )
    parser.set_defaults(include_videos=True)
    args = parser.parse_args(argv)

    script_dir = Path(__file__).resolve().parent
    env = load_env(script_dir / ".env")
    base_url = os.environ.get("IMMICH_URL") or env.get("IMMICH_URL")
    api_key = os.environ.get("IMMICH_API_KEY") or env.get("IMMICH_API_KEY")

    if not base_url or not api_key:
        sys.exit(
            "Missing IMMICH_URL or IMMICH_API_KEY. "
            "Create .env from .env.example in the script directory."
        )

    if args.list_albums:
        list_albums(base_url, api_key)
        return

    album_id = args.album_id
    if not album_id:
        chosen = pick_album_interactive(base_url, api_key)
        album_id = chosen["id"]

    download_album(
        base_url,
        api_key,
        album_id,
        Path(args.out),
        args.include_videos,
        args.dry_run,
    )


def main() -> None:
    interactive = sys.stdin.isatty() and sys.stdout.isatty()
    exit_code = 0
    try:
        run()
    except KeyboardInterrupt:
        print("\nCancelled.")
        exit_code = 130
    except SystemExit as e:
        # argparse / sys.exit("msg") path — preserve the code, let the message
        # (already printed by SystemExit) stand.
        exit_code = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
    except Exception as e:
        print(f"\nUnexpected error: {e}", file=sys.stderr)
        traceback.print_exc()
        exit_code = 1
    finally:
        if interactive:
            try:
                input("\nPress Enter to close…")
            except (EOFError, KeyboardInterrupt):
                pass
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
