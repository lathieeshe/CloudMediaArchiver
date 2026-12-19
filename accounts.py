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
from download import HOME, executable, label, main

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
    return input(prompt+(f" [{default}]" if default else "")+": ").strip() or default
def engine_path(provider):
    if provider=="icloud":
        default=executable("icloudpd") or str(Path.home()/"Tools"/("icloudpd.exe" if os.name=="nt" else "icloudpd"))
    else:default=str(Path.home()/("Tools" if os.name=="nt" else "Downloads")/"gopro-bulk-downloader"/"gopro-download.mjs")
    p=Path(ask("Engine path",default)).expanduser().resolve()
    if not p.is_file():raise ValueError("Engine not found. See README installation guide.")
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
    a={"provider":provider,"engine":engine_path(provider),"out":str(Path(ask("Destination folder",str(Path.home()/"Movies"/name))).expanduser().resolve()),"media":"Both"}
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
def download(accounts):
    name=choose(accounts);a=accounts[name]
    start=ask("From date YYYY-MM-DD",a.get("start","1900-01-01"))
    end=ask("Through date YYYY-MM-DD",dt.date.today().isoformat())
    if dt.date.fromisoformat(start)>dt.date.fromisoformat(end):raise ValueError("Start must not follow end.")
    media=ask("Videos, Photos or Both",a.get("media","Both")).capitalize()
    if media not in ("Videos","Photos","Both"):raise ValueError("Choose Videos, Photos or Both")
    out=str(Path(ask("Destination",a["out"])).expanduser().resolve())
    if any(k!=name and Path(v["out"]).resolve()==Path(out) for k,v in accounts.items()):raise ValueError("Destination belongs to another profile.")
    a.update(out=out,media=media,start=start);save(accounts)
    args=[a["provider"],"--engine",a["engine"],"--out",out,"--start",start,"--end",end,"--media",media]
    if a["provider"]=="icloud":args+=["--account",a["email"]]
    elif a.get("profile"):args+=["--profile",a["profile"]]
    if ask("Preview only? y/n","y").lower()!="n":args+=["--dry-run"]
    rc=main(args)
    print(f"Engine exit code: {rc}. Reconnect if authentication expired.")
def menu():
    while True:
        accounts=load()
        print("\nCloudMediaArchiver 1.1.0\n1. Connect iCloud account\n2. Connect GoPro account\n3. Download / preview\n4. Reconnect account\n5. Manage saved accounts\n6. Exit")
        try:
            option=ask("Choose","3")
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
            else:print("Choose 1 to 6.")
        except (ValueError,OSError,subprocess.SubprocessError) as e:print("Error:",e)
        except KeyboardInterrupt:print("\nCancelled.")
