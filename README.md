# CloudMediaArchiver

Original-quality GoPro and iCloud downloads only. No Keepsake dependencies, GUI, catalogue or AI.

## Setup
Install Python 3.11+. For GoPro install Node.js 22.5+ and obtain a compatible copy of https://github.com/kavisanghavi/gopro-bulk-downloader separately (review its license; no upstream source is redistributed). For iCloud install the icloudpd executable (1.36.2 or newer) from https://github.com/icloud-photos-downloader/icloud_photos_downloader/releases.

```sh
git clone https://github.com/lathieeshe/CloudMediaArchiver.git
cd CloudMediaArchiver
python3 download.py --help
```

## Mac examples
```sh
python3 download.py gopro --out "$HOME/Movies/GoPro-2026" --start 2026-01-01 --end 2026-12-31 --media Videos --dry-run
python3 download.py icloud --out "$HOME/Movies/iPhone-2026" --start 2026-01-01 --end 2026-12-31 --media Videos --dry-run
```

Remove --dry-run to download. GoPro defaults to ~/Downloads/gopro-bulk-downloader/gopro-download.mjs; use --engine for a different path and --profile for a specific Chrome profile. Sign in to your own account in Chrome first. iCloud prompts for email and engine authentication locally. Use a distinct destination per account. --media Both downloads photos and videos including Live Photo motion where supported; Photos excludes motion. Dates are inclusive. Omit dates for the default range (1900 through today).

Original Mac Apple Photos alternative (requires osxphotos and the appropriate local Photos library):
```sh
caffeinate -i osxphotos export "$HOME/Movies/iPhone-2026" --only-movies --from-date 2026-01-01 --to-date 2026-12-31 --directory "{created.year}-{created.mm}-{created.dd}" --download-missing --use-photokit --skip-edited --update --verbose
```

## Windows PowerShell
```powershell
py download.py icloud --out "D:\CloudArchive\My-iCloud" --media Both --dry-run
py download.py gopro --engine "C:\Tools\gopro-bulk-downloader\gopro-download.mjs" --out "D:\CloudArchive\GoPro" --media Both --dry-run
```
GoPro on Windows uses manual session authentication according to upstream instructions. Enter your own session locally at the hidden prompt, never share it. iCloud sessions are stored locally under ~/.cloudmediaarchiver/sessions.

## Safety
No delete or transcoding flags. Rerun against the same destination to skip or resume files where the underlying engine supports it. Never overlap jobs to the same destination. Separate each account's folder. No automatic sync or deduplication. GoPro date filtering uses a temporary local patch of the upstream engine; incompatible versions fail closed. Verify complete downloads before removing anything from the cloud. Live authentication and cross-platform execution have not been validated for this extracted CLI. Never commit personal media or credentials.
