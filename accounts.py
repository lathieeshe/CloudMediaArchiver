"""Local interactive account profiles. Passwords and MFA are handled by icloudpd."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import webbrowser
from download import HOME, executable, label, main, VERSION

CONFIG=HOME/"accounts.json"
def load():
    return json.loads(CONFIG.read_text(encoding="utf8")) if CONFIG.exists() else {}
def save(accounts):
    fd,tmp=tempfile.mkstemp(dir=HOME,prefix=".accounts-")
    try:
        with os.fdopen(fd,"w",encoding="utf8") as f:
            json.dump(accounts,f,indent=2);f.flush();os.fsync(f.fileno())
        os.replace(tmp,CONFIG)
    finally:Path(tmp).unlink(missing_ok=True)
def ask(prompt,default=""):
    while True:
        value=input(prompt+(f" [{default}]" if default else "")+": ").strip()
        if value.lower() in ("?","help"):
            help_me();continue
        return value or default
def help_me():
    print("""
CLOUDMEDIAARCHIVER | HELP & GETTING STARTED
==========================================
1. Connect an account (iCloud or GoPro).
2. Choose Download / preview and select the account.
3. Choose dates, videos/photos, and destination.
4. Preview first. To download, repeat and choose actual download.
5. Return anytime; your profiles are saved on this computer.

Press Enter to accept a value in [brackets].
Type help or ? at a menu prompt for this guide.
Press Ctrl+C to cancel a step or stop a download.
No cloud deletion is performed. Existing files are not guaranteed
to deduplicate if downloaded with different tools.

iCloud: enter your Apple password in the hidden engine prompt.
Complete the verification code on your trusted device.
If indexing stalls, the engine retries with a warning when supported.
On Mac, choose Mac Photos export if direct iCloud fails.

GoPro: sign into Chrome with the intended account.
Leave Chrome profile blank if you only have one.
Windows requires the upstream manual session procedure.

Destination: the folder where your photos/videos are saved.
Use a separate folder per account, including on external drives.
Engine: a helper program required to access the cloud service.
The setup check below explains how to install missing helpers.
""")
    print("Full guide: https://github.com/lathieeshe/CloudMediaArchiver#readme")
    if input("Open full guide in your browser? [y/N]: ").strip().lower()=="y":
        webbrowser.open("https://github.com/lathieeshe/CloudMediaArchiver#readme")

def default_engine(provider):
    if provider=="icloud":
        candidates=[executable("icloudpd"),Path.home()/"Tools"/("icloudpd.exe" if os.name=="nt" else "icloudpd")]
    else:
        candidates=[Path.home()/folder/"gopro-bulk-downloader"/"gopro-download.mjs" for folder in ("GitHub","Downloads","Tools")]
    return next((str(p) for p in candidates if p and Path(p).is_file()),str(candidates[-1]))

def setup_check(accounts=None):
    print("\nSETUP CHECK")
    print("Python:",sys.version.split()[0])
    for tool,url in (("icloudpd","https://github.com/icloud-photos-downloader/icloud_photos_downloader/releases"),("node","https://nodejs.org/en/download"),("git","https://git-scm.com/downloads"),("osxphotos","https://github.com/RhetTbull/osxphotos")):
        if tool=="osxphotos" and sys.platform!="darwin":continue
        path=executable(tool)
        if tool=="icloudpd" and not path and Path(default_engine("icloud")).is_file():path=default_engine("icloud")
        print(f"{tool}: {path or 'NOT FOUND'}")
        if not path:
            print("  Install:",url)
            if sys.platform=="darwin" and executable("brew") and tool=="icloudpd":print("  Terminal: brew install icloudpd")
    gopro=default_engine("gopro")
    print("GoPro helper:",gopro if Path(gopro).is_file() else "NOT FOUND")
    if not Path(gopro).is_file():
        print("  Download: https://github.com/kavisanghavi/gopro-bulk-downloader")
        print("  Follow its installation and authentication instructions.")
    for name,a in (accounts or {}).items():
        print("Saved profile:",name,"| helper:", "found" if Path(a["engine"]).is_file() else "missing")
    print("Only install helpers for the services you use.")
    print("Full setup: https://github.com/lathieeshe/CloudMediaArchiver#readme")
    if input("Open installation guide? [y/N]: ").strip().lower()=="y":webbrowser.open("https://github.com/lathieeshe/CloudMediaArchiver#readme")

def folder_path(value):
    import shlex
    # Finder drag-and-drop may insert shell escapes, whereas typed paths are literal.
    if sys.platform!="win32" and ("\\ " in value or value.startswith(("'",'"'))):
        try:
            parts=shlex.split(value)
            if len(parts)==1:value=parts[0]
        except ValueError:pass
    elif sys.platform=="win32":value=value.strip('"')
    return str(Path(value).expanduser().resolve())
def destination(prompt,default):
    print("Choose where files will be saved. Paste a folder path or press Enter to keep the suggested folder.")
    return folder_path(ask(prompt,default))


def engine_path(provider):
    from setup_tools import ensure
    if not ensure(provider):raise ValueError("Setup cancelled.")
    default=default_engine(provider)
    if Path(default).is_file():
        print("Helper found automatically:",default)
        if ask("Use this helper? (y/n)","y").lower()=="y":return default
    else:
        print("Required helper is not installed or could not be located.")
        setup_check()
    p=Path(folder_path(ask("Paste helper file path",default)))
    if not p.is_file():raise ValueError("Helper not found. Choose Help / setup check from the main menu.")
    return str(p)
def authenticate(a):
    if a["provider"]=="icloud":
        session=HOME/"sessions"/hashlib.sha256(a["email"].casefold().encode()).hexdigest()[:16]
        session.mkdir(parents=True,exist_ok=True,mode=0o700)
        print("Complete Apple password and verification prompts below. No password is saved in this menu.")
        rc=subprocess.call([a["engine"],"--username",a["email"],"--cookie-directory",str(session),"--password-provider","keyring","--password-provider","console","--mfa-provider","console","--auth-only"])
        print("Authentication completed." if rc==0 else f"Authentication failed (exit {rc}). Retry Connect account.")
        return rc==0
    print("Sign in to your own GoPro account in Chrome.")
    if sys.platform=="darwin":
        cmd=["open","-a","Google Chrome","--args"]
        if a.get("profile"):cmd+=["--profile-directory="+a["profile"]]
        cmd+=["https://gopro.com/login"]
        subprocess.run(cmd,check=True)
    else:
        webbrowser.open("https://gopro.com/login")
    input("Press Enter after signing in. ")
    print("Browser opened; session is not verified until a download preview succeeds.")
    if sys.platform!="darwin":print("Windows still requires upstream manual session authentication at download time.")
    return True
def add(accounts,provider):
    name=label(ask("Profile name (e.g. My-iCloud or Wife-iCloud)"))
    if name in accounts:raise ValueError("Profile already exists; use Reconnect or Edit.")
    a={"provider":provider,"engine":engine_path(provider),"out":destination("Destination folder",str(Path.home()/("Videos" if os.name=="nt" else "Movies")/name)),"media":"Both"}
    if any(Path(v["out"]).resolve()==Path(a["out"]) for v in accounts.values()):raise ValueError("Choose a separate destination for each account.")
    if provider=="icloud":
        a["email"]=ask("Apple account email")
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+",a["email"]):raise ValueError("Invalid email.")
    elif sys.platform=="darwin":a["profile"]=ask("Chrome profile directory (optional)")
    accounts[name]=a;save(accounts)
    authenticate(a)
def choose(accounts):
    names=sorted(accounts)
    if not names:raise ValueError("Connect an account first.")
    for i,n in enumerate(names,1):print(f"{i}. {n} ({accounts[n]['provider']})")
    n=int(ask("Select account"))
    if not 1<=n<=len(names):raise ValueError("Invalid selection")
    return names[n-1]
def library_command(a,flag,library=None):
    session=HOME/"sessions"/hashlib.sha256(a["email"].casefold().encode()).hexdigest()[:16]
    session.mkdir(parents=True,exist_ok=True,mode=0o700)
    cmd=[a["engine"],"--username",a["email"],"--cookie-directory",str(session),"--password-provider","keyring","--password-provider","console","--mfa-provider","console"]
    if library:cmd+=["--library",library]
    return cmd+[flag]

def discover_libraries(a):
    # Keep stdin attached and echo output in real time so authentication prompts remain usable.
    cmd=library_command(a,"--list-libraries")
    result=[]
    with subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors="replace",bufsize=1) as proc:
        try:
            for line in proc.stdout:
                print(line,end="",flush=True)
                # Match only complete library identifiers from list output.
                m=re.search(r"(?:^|\s)(PrimarySync|SharedSync-[A-Za-z0-9_-]+)\s*$",line)
                if m and m.group(1) not in result:result.append(m.group(1))
            rc=proc.wait()
        except KeyboardInterrupt:
            proc.terminate();proc.wait();raise
    if rc:raise ValueError("Library discovery failed. Reconnect account and retry.")
    if not result:raise ValueError("No recognized library IDs returned. Check engine version and output; no downloads started.")
    return result

def select_libraries(a):
    print("\n1. All iCloud libraries (recommended; excludes traditional Shared Albums)\n2. Personal library only\n3. Shared Photo Library only\n4. Select library and specific albums\n5. Traditional Shared Albums only\n6. Mac Photos export (alternative to direct iCloud)")
    choice=ask("Library selection","1")
    if choice=="6":return [("MacPhotos",[])]
    if choice=="5":return [("TraditionalSharedAlbums",[])]
    if choice=="2":return [("PrimarySync",[])]
    if choice not in ("1","3","4"):raise ValueError("Select 1 to 6.")
    libs=discover_libraries(a)
    if choice=="3":
        libs=[x for x in libs if x.startswith("SharedSync-")]
        if not libs:raise ValueError("No accessible Shared Photo Library found.")
    if choice=="4":
        for i,lib in enumerate(libs,1):print(f"{i}. {lib}")
        i=int(ask("Select library"))
        if not 1<=i<=len(libs):raise ValueError("Invalid library")
        lib=libs[i-1]
        if subprocess.call(library_command(a,"--list-albums",lib)):raise ValueError("Album listing failed.")
        print("Traditional Shared Albums may not be listed.")
        albums=[]
        while True:
            name=ask("Exact album name (blank to finish)")
            if not name:break
            if name not in albums:albums.append(name)
        if not albums:raise ValueError("No albums selected.")
        return [(lib,albums)]
    return [(lib,[]) for lib in libs]

def shared_albums(a,out,start,end,media,preview,shared=True):
    if sys.platform!="darwin":
        print("Traditional Shared Albums: automatic export is Mac-only. On Windows, save shared items into your personal library using Apple Photos on an Apple device, or export them manually to a separate folder.")
        return 2
    from setup_tools import ensure
    if not executable("osxphotos") and not ensure("photos",photos=True):return 2
    engine=executable("osxphotos")
    if not engine:
        print("Install osxphotos using the README instructions, then retry.")
        return 2
    print("Mac Photos uses the account currently open in Photos. Verify it is the intended account.")
    if ask("Correct Photos library is active? y/n","n").lower()!="y":return 2
    album=ask("Exact Shared Album name (blank for all)") if shared else ""
    target=Path(out).with_name(Path(out).name+"-SharedAlbums") if shared else Path(out)
    cmd=[engine,"export",str(target),"--from-date",start,"--to-date",(dt.date.fromisoformat(end)+dt.timedelta(days=1)).isoformat(),"--directory","{folder_album}/{created.year}-{created.mm}-{created.dd}","--skip-edited","--update"]
    if shared:cmd+=["--shared"]
    else:
        cmd+=["--not-shared","--use-photokit"]
        cmd[cmd.index("--directory")+1]="{created.year}-{created.mm}-{created.dd}"
    if album:cmd+=["--album",album]
    if media=="Videos":cmd+=["--only-movies","--skip-live"]
    if media=="Photos":cmd+=["--only-photos","--skip-live"]
    # osxphotos requires an existing destination even in preview mode.
    target.mkdir(parents=True,exist_ok=True)
    if preview:cmd+=["--dry-run"]
    else:cmd+=["--download-missing"]
    if shared:print("Shared copies may have reduced resolution; they are kept separately.")
    print("Export destination:",target,flush=True)
    from reporting import Report
    report=Report(target,media,start,end,preview)
    rc=1
    try:
        rc=subprocess.call(["/usr/bin/caffeinate","-i",*cmd])
        return rc
    except KeyboardInterrupt:
        rc=130;raise
    finally:report.finish(rc)

def date_range(value):
    """Expand YYYY, YYYY-MM or YYYY-MM-DD into inclusive bounds."""
    import calendar
    value=value.strip()
    if re.fullmatch(r"\d{4}",value):
        year=int(value)
        return dt.date(year,1,1),dt.date(year,12,31)
    if re.fullmatch(r"\d{4}-\d{2}",value):
        year,month=map(int,value.split("-"))
        return dt.date(year,month,1),dt.date(year,month,calendar.monthrange(year,month)[1])
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}",value):
        day=dt.date.fromisoformat(value)
        return day,day
    raise ValueError("Enter a year (2026), month (2026-03), or exact date (2026-03-21).")

def custom_dates(today,a):
    print("Enter a year, month or exact date. Examples: 2026, 2026-03, 2026-03-21.")
    print("For a single year/month/day, leave the Through field blank.")
    while True:
        first=ask("From",a.get("start",str(today.year)))
        last=ask("Through (blank = same period)")
        try:
            start,end=date_range(first)
            if last:end=date_range(last)[1]
            if start>end:raise ValueError("Start must not follow end.")
            return start.isoformat(),end.isoformat()
        except ValueError as e:print("Invalid date range:",e)

def download(accounts):
    name=choose(accounts);a=accounts[name]
    today=dt.date.today()
    print(f"\nDate range: 1. All dates  2. {today.year} (this year)  3. {today.year-1} (last year)  4. Custom dates")
    period=ask("Choose date range","4" if a.get("start") else "2")
    if period=="1":start,end="1900-01-01",today.isoformat()
    elif period=="2":start,end=f"{today.year}-01-01",today.isoformat()
    elif period=="3":start,end=f"{today.year-1}-01-01",f"{today.year-1}-12-31"
    elif period=="4":start,end=custom_dates(today,a)
    else:raise ValueError("Choose a date range from 1 to 4.")
    if dt.date.fromisoformat(start)>dt.date.fromisoformat(end):raise ValueError("Start must not follow end.")
    print("1. Videos only  2. Photos only  3. Both")
    media=ask("Media type",a.get("media","Both")).capitalize()
    media={"1":"Videos","2":"Photos","3":"Both"}.get(media,media)
    if media not in ("Videos","Photos","Both"):raise ValueError("Choose Videos, Photos or Both")
    out=destination("Destination",a["out"])
    if any(k!=name and Path(v["out"]).resolve()==Path(out) for k,v in accounts.items()):raise ValueError("Destination belongs to another profile.")
    a.update(out=out,media=media,start=start,end=end);save(accounts)
    args=[a["provider"],"--engine",a["engine"],"--out",out,"--start",start,"--end",end,"--media",media]
    if a["provider"]=="icloud":args+=["--account",a["email"]]
    elif a.get("profile"):args+=["--profile",a["profile"]]
    print(f"\nReview: {name} | {media} | {start} through {end}\nSave to: {out}")
    print("1. Preview only (recommended)\n2. Start actual download\n3. Cancel")
    mode=ask("Choose","1")
    if mode=="3":return
    if mode not in ("1","2"):raise ValueError("Choose 1, 2 or 3.")
    if mode=="1":args+=["--dry-run"]
    else:
        from archive_index import roots
        if roots():
            print("Registered archives found. Exact duplicate checking stages downloads first; this can use extra bandwidth and disk space.")
            if ask("Check exact duplicates against existing archives? y/n","y").lower()=="y":args+=["--deduplicate"]
        else:print("To compare with other archive folders, register them using main menu option 9.")
    import time
    from reporting import elapsed
    started=time.monotonic()
    if a["provider"]=="icloud":
        libraries=select_libraries(a)
        failed=[]
        for lib,albums in libraries:
            if lib in ("TraditionalSharedAlbums","MacPhotos"):
                if "--deduplicate" in args:
                    print("Exact duplicate staging is not supported for Mac Photos exports yet. No export started.")
                    failed.append((lib,2));continue
                rc=shared_albums(a,out,start,end,media,"--dry-run" in args,shared=lib=="TraditionalSharedAlbums")
                if rc:failed.append((lib,rc))
                continue
            # Preserve the existing personal download path for backward compatibility.
            # Shared libraries use a reserved subfolder, with no cloud deletion flags.
            target=Path(out) if lib=="PrimarySync" else Path(out)/"_SharedLibraries"/lib
            for i,x in enumerate(args):
                if x=="--out":args[i+1]=str(target);break
            selected=args+["--library",lib]
            for album in albums:selected+=["--album",album]
            print(f"\nLibrary: {lib}\nDestination: {target}",flush=True)
            rc=main(selected)
            if rc==130:
                print("Cancelled; remaining libraries not attempted.");return
            if rc:failed.append((lib,rc))
        print("Failed libraries: "+str(failed) if failed else "All selected library operations finished successfully.")
    else:
        rc=main(args)
        print(f"Engine exit code: {rc}. Reconnect if authentication expired.")
    print("Total operation time:",elapsed(time.monotonic()-started))
def archive_menu():
    from archive_index import roots,register,unregister,connect,refresh
    while True:
        locations=roots()
        print("\nEXISTING ARCHIVES (read-only)")
        for i,p in enumerate(locations,1):print(f"{i}. {p} {'(offline)' if not p.is_dir() else ''}")
        print("A. Add folder   R. Remove registration   S. Scan   B. Back")
        action=ask("Choose","B").lower()
        if action=="b":return
        if action=="a":register(folder_path(ask("Existing media folder")))
        elif action=="r":
            i=int(ask("Folder number"))
            if not 1<=i<=len(locations):raise ValueError("Invalid folder number")
            unregister(locations[i-1])
            print("Registration removed. No media deleted.")
        elif action=="s":
            with connect() as db:
                _,count=refresh(db,locations)
            print("Indexed media files:",count)
        else:print("Choose A, R, S or B.")

def menu():
    from setup_tools import refresh
    refresh()
    while True:
        accounts=load()
        print(f"\n========================================\n CloudMediaArchiver {VERSION}\n========================================\n1. Connect iCloud account\n2. Connect GoPro account\n3. Download / preview\n4. Reconnect account\n5. Manage saved accounts\n6. Exit\n7. Help / how to use\n8. Setup check / install tools\n9. Manage existing archives\n\nSaved accounts: {len(accounts)} | Enter accepts the suggested choice.")
        try:
            option=ask("Choose","3" if accounts else "8")
            if option=="1":add(accounts,"icloud")
            elif option=="2":add(accounts,"gopro")
            elif option=="3":download(accounts)
            elif option=="4":authenticate(accounts[choose(accounts)])
            elif option=="5":
                name=choose(accounts);a=accounts[name]
                print("Destination:",a["out"],"\nEngine:",a["engine"])
                choice=ask("Edit engine/destination (e), forget profile (f), back (b)","b")
                if choice=="e":
                    out=str(Path(ask("Destination",a["out"])).expanduser().resolve())
                    if any(k!=name and Path(v["out"]).resolve()==Path(out) for k,v in accounts.items()):raise ValueError("Destination belongs to another profile.")
                    engine=Path(ask("Engine",a["engine"])).expanduser().resolve()
                    if not engine.is_file():raise ValueError("Engine not found.")
                    a.update(out=out,engine=str(engine));save(accounts)
                elif choice=="f" and ask("Forget profile only? Existing media and engine sessions remain. y/n","n").lower()=="y":
                    del accounts[name];save(accounts)
            elif option=="6":return 0
            elif option=="7":help_me()
            elif option=="8":
                from setup_tools import ensure
                setup_check(accounts)
                print("Install missing tools: 1. iCloud  2. GoPro  3. Both  4. Mac Photos  5. Back")
                choice=ask("Choose","5")
                if choice in ("1","3"):ensure("icloud",photos=sys.platform=="darwin")
                if choice in ("2","3"):ensure("gopro")
                if choice=="4":ensure("photos",photos=True)
            elif option=="9":archive_menu()
            else:print("Choose 1 to 9.")
        except (ValueError,OSError,subprocess.SubprocessError) as e:print("Error:",e)
        except KeyboardInterrupt:print("\nCancelled.")
