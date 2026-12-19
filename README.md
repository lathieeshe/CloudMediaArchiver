# CloudMediaArchiver

Original-quality GoPro and iCloud downloads only. No Keepsake dependencies, GUI, catalogue or AI.

## Quick start: interactive menu (v1.6.0)

### Start here if someone sent you this project

1. [Download ZIP](https://github.com/lathieeshe/CloudMediaArchiver/archive/refs/heads/main.zip) and extract it, or clone the repository.
2. The launchers offer to install Python if missing.
3. Windows: double-click Start-Windows.bat. Mac: open Terminal, type bash followed by a space, drag Start-Mac.command into Terminal, then press Enter. Alternatively run python3 download.py from the extracted folder.
4. Choose 8 for a setup check. Follow the instructions for the missing tools for your chosen service. Select the desired service and approve each proposed installation. Python helpers use a private virtual environment; Mac system packages use Homebrew and Windows packages use winget. Administrator approval, OS permissions, internet access or a restart may be required. Existing tools are reused. If the package manager fails, follow the official manual installation instructions below.
5. Connect an account using option 1 or 2, then select option 3 and follow the numbered choices. Choose Preview first. Use actual download only after reviewing the result.

For returning users, press Enter at prompts to retain the displayed default. Date shortcuts include all dates, this year, last year and custom dates. Type help or ? at interactive prompts for help. Destination paths can contain spaces. Dragging a folder from Finder into the destination prompt is supported.

After installing the dependencies below, open Terminal or PowerShell in the CloudMediaArchiver directory.

Mac:
```sh
git pull
python3 download.py
```

Windows:
```powershell
git pull
py download.py
```

If you downloaded a ZIP rather than cloned the repository, download and extract the updated ZIP instead of using git pull.

Select:
1. Connect iCloud account: name your profile, choose the icloudpd executable and download destination, enter your Apple email, then complete the password and two-factor authentication prompts from icloudpd. Repeat for each family member. The engine saves authentication sessions separately for each email.
2. Connect GoPro account: select the engine and destination, then sign in through the browser. On Mac you can specify the Chrome profile directory, e.g. Default or Profile 1. Windows still requires the upstream manual authentication process at download time.
3. Download / preview: select a saved profile, choose dates and media, and confirm whether to run a preview or an actual download. Preview is the default.
4. Reconnect account: repeat authentication if a session expires.
5. Manage saved accounts: update engine or destination, or forget a local profile. Forgetting a profile does not remove downloaded files or engine sessions.
6. Exit.
7. Help / how to use: explanations and browser link to the guide. Type help or ? at interactive menu prompts.
8. Setup check / install tools: detect installed helper programs and show installation links. Only install dependencies for the services you use.

Profile settings are stored in ~/.cloudmediaarchiver/accounts.json, outside the repository. No passwords or verification codes are stored by the menu. icloudpd may consult your operating system keyring and keeps its own sensitive sessions locally; protect this folder. Signing into iCloud.com alone does not authorize icloudpd. See the [official iCloud authentication documentation](https://icloud-photos-downloader.github.io/icloud_photos_downloader/authentication.html).

The existing command-line arguments are still supported. Live account authentication and operating-system-specific integration require testing.

## iCloud personal and shared libraries (v1.2.0)

After selecting an iCloud account and download preferences, choose all accessible libraries (default), personal only, shared only, or selected albums in a discovered library. The engine lists accessible libraries using --list-libraries; discovery must succeed before an all-library download begins. Each library is processed separately with its own result. The personal library retains your existing destination; shared libraries are stored beneath _SharedLibraries/<library ID>/ in that destination. Existing downloads are not moved or removed.

For scripted downloads, specify --library PrimarySync or the exact SharedSync-ID reported by icloudpd. Use --album "Album name" repeatedly for multiple albums. To list libraries manually, run icloudpd --username YOUR_EMAIL --list-libraries; to list albums, add --library LIBRARY_ID --list-albums. The interactive menu uses your existing saved session directory. See [upstream library selection documentation](https://icloud-photos-downloader.github.io/icloud_photos_downloader/selecting.html).

Shared Photo Library is different from traditional Shared Albums. Traditional Shared Albums are handled separately by the Mac Photos export feature below. Media saved into a personal library can be downloaded there, but quality depends on the available copy. Shared library access depends on what Apple and icloudpd expose to the authenticated account. No automatic cross-library or cross-account deduplication is performed, and no pruning or deletion flags are used. Live account discovery and downloads require testing.

## iCloud indexing troubleshooting

Version 1.4 and later detect the specific "has not finished indexing yet" error and retry with --ignore-indexing-state if the installed engine advertises that option. This may produce an incomplete archive; rerun after indexing finishes. On Mac, library selection option 6 uses the active Photos library through osxphotos as an alternative. Verify the active account first. Do not assume matching filenames across export tools guarantee deduplication.

## Traditional Shared Albums (v1.3.0)

On macOS, install osxphotos using the optional installation steps below. Open Apple Photos, verify the correct Apple account and library are active, and enable Shared Albums in Photos settings. Allow Photos and automation access if macOS prompts.

In the download menu, choose all accessible sources (option 1) or traditional Shared Albums only (option 5). Confirm the active Mac Photos library belongs to the selected account. Enter an exact Shared Album name, or leave blank to export all accessible traditional Shared Albums. The wrapper uses the osxphotos --shared filter, date and media selection, update mode, and download-missing for actual exports. Preview mode uses --dry-run. Files are saved beneath _TraditionalSharedAlbums, grouped by album and date, separately from the full-original cloud archives.

The Mac Photos library is independent of icloudpd authentication: choosing another saved iCloud profile does NOT switch the Mac Photos account. Confirm the correct library before each export. Shared copies may be compressed; the original resolution cannot be recovered if Apple does not expose it. Do not interpret a successful engine exit as proof all items were available: inspect the export report and missing-file messages.

Windows: automatic traditional Shared Album export is not supported. Save desired shared media into your personal library using Apple Photos on an Apple device, or export manually to a separate directory. An all-sources run reports the traditional Shared Album step as unavailable rather than silently declaring complete success.

See [osxphotos CLI documentation](https://rhettbull.github.io/osxphotos/cli.html). Live Mac Photos export has not been tested by this project.

## Installation from scratch

### 1. Download the required tools

| Tool | Required for | Official download |
| --- | --- | --- |
| Python 3.11 or newer | Both services | [Python downloads](https://www.python.org/downloads/) |
| Git | Cloning and updating the downloader (optional if using ZIP) | [Git downloads](https://git-scm.com/downloads) |
| Node.js 22.5 or newer | GoPro only | [Node.js downloads](https://nodejs.org/en/download) |
| Google Chrome | GoPro browser authentication on Mac; manual authentication on Windows | [Chrome](https://www.google.com/chrome/) |
| GoPro bulk downloader | GoPro only | [Upstream repository](https://github.com/kavisanghavi/gopro-bulk-downloader) |
| icloudpd 1.36.2 or newer | iCloud only | [Release downloads](https://github.com/icloud-photos-downloader/icloud_photos_downloader/releases) / [Installation guide](https://icloud-photos-downloader.github.io/icloud_photos_downloader/install.html) |
| Homebrew and osxphotos | Optional Mac Apple Photos alternative only | [Homebrew](https://brew.sh/) / [osxphotos](https://github.com/RhetTbull/osxphotos) |

You do not need Node.js or the GoPro engine if you only download iCloud media. No FFmpeg, AI models, database, Python third-party packages or Keepsake installation is required by this wrapper.

### 2. macOS setup

Install Python using the official macOS installer. Install Git using the official instructions (or run `git --version` and accept the Apple command-line tools installation prompt). If using GoPro, install Node.js using the official macOS package and install Chrome.

Open Terminal and check the tools:

```sh
python3 --version
git --version
node --version  # GoPro only
```

Clone CloudMediaArchiver:

```sh
mkdir -p "$HOME/Downloads"
cd "$HOME/Downloads"
git clone https://github.com/lathieeshe/CloudMediaArchiver.git
cd CloudMediaArchiver
python3 download.py --help
```

Alternatively, use [Download ZIP](https://github.com/lathieeshe/CloudMediaArchiver/archive/refs/heads/main.zip), unzip it, and open Terminal in the extracted directory. Git is not needed for that option.

**Install GoPro support (only if needed):**

```sh
cd "$HOME/Downloads"
git clone https://github.com/kavisanghavi/gopro-bulk-downloader.git
cd gopro-bulk-downloader
node gopro-download.mjs --help
```

If you already have this checkout, skip cloning. Follow its README for any upstream dependencies. The wrapper defaults to this path; it checks compatibility and temporarily adds the requested date filter without editing the upstream checkout.

Sign in to your own GoPro account in Chrome. Read the [upstream authentication instructions](https://github.com/kavisanghavi/gopro-bulk-downloader). macOS may request access to Chrome credentials; review the request and upstream code before granting access. Use the correct Chrome profile.

**Install iCloud support (only if needed):**

1. Open the [icloudpd releases page](https://github.com/icloud-photos-downloader/icloud_photos_downloader/releases).
2. Under Assets choose the icloudpd executable/archive for your Mac's processor (Apple Silicon arm64 or Intel x86_64). Extract if needed. Rename the executable to icloudpd if it has a platform-specific name.
3. Put it in a known location, for example ~/Tools/icloudpd. Do not choose the separate icloud executable.
4. In Terminal run:

```sh
chmod +x "$HOME/Tools/icloudpd"
"$HOME/Tools/icloudpd" --version
```

If macOS blocks it, consult the official installation guide and verify the downloaded executable before using the normal Privacy & Security approval process. Do not disable Gatekeeper.

Run the downloader using the explicit engine path:

```sh
cd "$HOME/Downloads/CloudMediaArchiver"
python3 download.py icloud --engine "$HOME/Tools/icloudpd" --out "$HOME/Movies/My-iCloud" --media Both --dry-run
```

You can omit --engine if icloudpd is already on PATH. Enter your Apple account email, password and two-factor authentication only in the local engine prompts. Apple web access and account security settings may affect compatibility. Do not weaken account security merely to use this tool.

### 3. Windows setup

Install Python from [python.org](https://www.python.org/downloads/windows/) (enable the PATH option if offered), Git from [Git for Windows](https://git-scm.com/download/win), and, for GoPro, Node.js and Chrome from the links above. Open a new PowerShell window:

```powershell
py --version
git --version
node --version  # GoPro only
Set-Location "$HOME\Downloads"
git clone https://github.com/lathieeshe/CloudMediaArchiver.git
Set-Location CloudMediaArchiver
py download.py --help
```

**GoPro on Windows:**

```powershell
New-Item -ItemType Directory -Force "$HOME\Tools" | Out-Null
Set-Location "$HOME\Tools"
git clone https://github.com/kavisanghavi/gopro-bulk-downloader.git
Set-Location gopro-bulk-downloader
node gopro-download.mjs --help
Set-Location "$HOME\Downloads\CloudMediaArchiver"
py download.py gopro --engine "$HOME\Tools\gopro-bulk-downloader\gopro-download.mjs" --out "D:\CloudArchive\GoPro" --media Videos --dry-run
```

Replace D: with your actual storage drive. Sign in to your own GoPro account and follow upstream manual session instructions; enter the session at the hidden terminal prompt.

**iCloud on Windows:**

Download the Windows icloudpd executable/archive from the [release assets](https://github.com/icloud-photos-downloader/icloud_photos_downloader/releases), extract it if needed, and place the executable at e.g. $HOME\Tools\icloudpd.exe (rename as needed).

```powershell
& "$HOME\Tools\icloudpd.exe" --version
Set-Location "$HOME\Downloads\CloudMediaArchiver"
py download.py icloud --engine "$HOME\Tools\icloudpd.exe" --out "D:\CloudArchive\My-iCloud" --media Both --dry-run
```

### 4. Start, stop and resume downloads

Check the dry-run output, then repeat the same command without --dry-run. Use Ctrl+C to stop; wait for the engine to exit. Repeat the command with the same account and destination to retry. GoPro and iCloud engines differ in resume behavior. Do not run two jobs targeting the same folder.

For another family member, repeat the iCloud command with a different destination, e.g. Wife-iCloud, and enter that person's email at the prompt. Keep all sessions and credentials local. Dates are inclusive; --media accepts Videos, Photos or Both (case-sensitive).

### 5. Optional macOS Photos alternative

If you prefer exporting directly from the active Apple Photos library rather than signing into iCloud through icloudpd, install Homebrew following [brew.sh](https://brew.sh/). Follow its post-install PATH instructions, then:

```sh
brew tap RhetTbull/osxphotos
brew trust --formula rhettbull/osxphotos/osxphotos
brew install rhettbull/osxphotos/osxphotos
osxphotos --version
```

Review the third-party formula before trusting it. See the Mac export example below. Allow Photos access when prompted and verify the active Photos library is the one you want. This method does not independently sign into multiple iCloud accounts.

### 6. Updating and troubleshooting

Run `git pull` from the CloudMediaArchiver directory to update this wrapper. Update the external tools separately using their official instructions. If a command is not found, open a new terminal after installation, check PATH or pass --engine with the full executable path. If the GoPro compatibility check fails, use a compatible upstream checkout rather than bypassing the filter. Authentication failures should be resolved using the provider's and engine's official guidance. Check available storage before a large download.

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
