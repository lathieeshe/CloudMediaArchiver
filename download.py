"""CloudMediaArchiver 0.1.0. Local desktop launcher; external engines required."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import getpass

VERSION = "1.8.0"
HOME = Path.home() / ".cloudmediaarchiver"
HOME.mkdir(mode=0o700, exist_ok=True)
SCRIPT = Path(__file__).resolve()

def executable(name):
    return shutil.which(name) or next((str(p) for p in (
        Path("/opt/homebrew/bin") / name, Path("/usr/local/bin") / name,
        Path.home() / ".local/bin" / name) if p.is_file()), None)

def label(value):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", value):
        raise ValueError("Archive name must contain only letters, numbers, hyphens or underscores.")
    if value.upper() in {"CON","PRN","AUX","NUL",*[f"COM{i}" for i in range(1,10)],*[f"LPT{i}" for i in range(1,10)]}:
        raise ValueError("Choose a different archive name.")
    return value

def make_command(job):
    provider, media = job["provider"], job["media"]
    out = job["out"]
    start, end = job["start"], job["end"]
    if provider == "iCloud":
        exe = job["engine"] or executable("icloudpd")
        if not exe: raise ValueError("Install icloudpd or choose its executable.")
        args = [exe, "--username", job["account"], "--directory", out,
                "--cookie-directory", job["session"], "--password-provider", "keyring", "--password-provider", "console", "--mfa-provider", "console", "--size", "original", "--force-size",
                "--folder-structure", "{:%Y-%m-%d}", "--skip-created-before", start,
                "--skip-created-after", end + "T23:59:59.999999", "--live-photo-size", "original"]
        args += ["--library",job.get("library","PrimarySync")]
        for album in job.get("albums",[]):args += ["--album",album]
        if media == "Videos": args += ["--skip-photos", "--skip-live-photos"]
        if media == "Photos": args += ["--skip-videos", "--skip-live-photos"]
        if job["preview"]: args += ["--dry-run"]
        return args
    node = executable("node")
    if not node: raise ValueError("Install Node.js 22.5 or newer.")
    source = Path(job["engine"]).expanduser().resolve()
    if not source.is_file(): raise ValueError("Select gopro-download.mjs from the upstream GoPro downloader.")
    # Make a temporary derivative on the user's computer; do not redistribute upstream.
    return [node, str(source), "--out", out, "--types",
            {"Videos":"video","Photos":"photo","Both":"all"}[media],
            "--quality", "source", "--concurrency", str(job["parallel"])]

def prepare_gopro(job, cmd, temp):
    source = Path(cmd[1])
    for folder in ("lib",):
        shutil.copytree(source.parent / folder, temp / folder)
    original = source.read_text(encoding="utf-8")
    needle = "    media.push(m);"
    if original.count(needle) != 1:
        raise ValueError("Unsupported GoPro engine version; expected one media.push(m) line.")
    # Guard original-only and filter before planning any files.
    patch = ('    const archiveDate = (m.captured_at || m.created_at || "").slice(0, 10);\n'
             '    if (!/^\\d{4}-\\d{2}-\\d{2}$/.test(archiveDate) || archiveDate < '
             + json.dumps(job["start"]) + ' || archiveDate > ' + json.dumps(job["end"]) + ') continue;\n')
    target = temp / "gopro-download.mjs"
    target.write_text(original.replace(needle, patch + needle, 1), encoding="utf-8")
    cmd[1] = str(target)
    if job["preview"]: cmd.append("--dry-run")
    if job["auth"] == "Mac browser":
        if sys.platform != "darwin": raise ValueError("Mac browser authentication is macOS only.")
        if job["profile"]: cmd += ["--profile", job["profile"]]
    return cmd


def run_icloud(cmd,engine,env,report):
    """Keep auth prompts interactive; retry only the observed indexing failure."""
    import threading
    import collections
    def attempt(args):
        tail=collections.deque(maxlen=100)
        # stderr contains engine logging; stdout and stdin remain attached to terminal.
        with subprocess.Popen(args,env=env,stderr=subprocess.PIPE,text=True,errors="replace",bufsize=1) as proc:
            indexing=[False]
            def read():
                for line in proc.stderr:
                    if "has not finished indexing yet" in line.lower():indexing[0]=True
                    tail.append(line)
                    report.observe(line)
                    # Suppress verbose debug request dumps; retain prompts, progress and errors.
                    if re.search(r"\d+/\d+\s+\[",line):
                        if sys.stderr.isatty():sys.stderr.write("\r"+line.strip()+" "*4);sys.stderr.flush()
                    elif not (report.preview and " INFO " in line and "Downloaded " in line):
                        sys.stderr.write(line);sys.stderr.flush()
            t=threading.Thread(target=read,daemon=True);t.start()
            try:
                rc=proc.wait();t.join()
            except KeyboardInterrupt:
                proc.terminate();proc.wait();t.join();raise
        return rc,indexing[0]
    try:
        helptext=subprocess.run([engine,"--help"],capture_output=True,text=True,timeout=20).stdout
    except (OSError,subprocess.SubprocessError):helptext=""
    if "--log-level" in helptext:cmd=cmd+["--log-level","info"]
    rc,indexing=attempt(cmd)
    if rc and indexing:
        if "--ignore-indexing-state" not in helptext:
            print("This icloudpd version lacks the indexing workaround. Update it or use Mac Photos export.")
            return rc
        print("\nWARNING: Apple's indexing is incomplete. Retrying with --ignore-indexing-state. Results may omit media; do not treat this as a complete backup.",flush=True)
        report.bypass=True
        rc,_=attempt(cmd+["--ignore-indexing-state"])
        print("Indexing bypass used: library completeness remains UNVERIFIED.",flush=True)
    return rc

def main(argv=None):
    import argparse
    p=argparse.ArgumentParser(description="Download original cloud media to local folders. No deletion or transcoding.")
    p.add_argument("provider",choices=["gopro","icloud"])
    p.add_argument("--out",required=True,help="Exact destination directory, use a separate folder per account")
    p.add_argument("--start",default="1900-01-01")
    p.add_argument("--end",default=dt.date.today().isoformat())
    p.add_argument("--media",choices=["Videos","Photos","Both"],default="Both")
    p.add_argument("--account",default="",help="Apple account email; prompted if omitted")
    p.add_argument("--engine",default="",help="Path to icloudpd or upstream gopro-download.mjs")
    p.add_argument("--profile",default="",help="Chrome profile on Mac")
    p.add_argument("--manual-session",action="store_true")
    p.add_argument("--parallel",type=int,choices=range(1,6),default=3)
    p.add_argument("--dry-run",action="store_true")
    p.add_argument("--deduplicate",action="store_true",help="Stage downloads and compare exact file content with registered archives")
    p.add_argument("--library",default="PrimarySync",help="iCloud library ID from --list-libraries")
    p.add_argument("--album",action="append",default=[],help="Exact album name; repeat to select multiple")
    a=p.parse_args(argv)
    start,end=dt.date.fromisoformat(a.start),dt.date.fromisoformat(a.end)
    if start>end:p.error("Start must precede end.")
    account=a.account.strip()
    if a.provider=="icloud" and not account:account=input("Apple account email: ").strip()
    if a.provider=="icloud" and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+",account):p.error("Invalid email")
    engine=a.engine or (str(Path.home()/"Downloads/gopro-bulk-downloader/gopro-download.mjs") if a.provider=="gopro" else executable("icloudpd"))
    job=dict(provider="GoPro" if a.provider=="gopro" else "iCloud",media=a.media,out=str(Path(a.out).expanduser().resolve()),start=start.isoformat(),end=end.isoformat(),account=account,engine=engine,session=str(HOME/"sessions"/hashlib.sha256(account.casefold().encode()).hexdigest()[:16]),parallel=a.parallel,preview=a.dry_run,auth="Manual session" if a.manual_session or sys.platform!="darwin" else "Mac browser",profile=a.profile)
    job.update(library=a.library,albums=a.album)
    env=os.environ.copy();env.pop("GOPRO_COOKIE",None)
    try:
        with tempfile.TemporaryDirectory(prefix="cloudmedia-") as td:
            destination=Path(job["out"])
            stage=None
            if a.deduplicate and not a.dry_run:
                destination.mkdir(parents=True,exist_ok=True)
                stage=Path(tempfile.mkdtemp(prefix=".cloudmedia-stage-",dir=destination))
                job["out"]=str(stage)
                print("Exact duplicate mode: downloads are staged first; existing archives remain untouched.")
                print("Recovery folder:",stage,flush=True)
            cmd=make_command(job)
            if a.provider=="gopro":
                cmd=prepare_gopro(job,cmd,Path(td))
                if job["auth"]=="Manual session":
                    print("Follow the upstream manual session instructions for your own GoPro account.")
                    cookie=getpass.getpass("GoPro session cookie (not saved): ").strip()
                    if not cookie:raise ValueError("No session supplied.")
                    env["GOPRO_COOKIE"]=cookie
            else:Path(job["session"]).mkdir(parents=True,exist_ok=True,mode=0o700)
            Path(job["out"]).mkdir(parents=True,exist_ok=True)
            print("Destination:",job["out"],flush=True)
            if sys.platform=="darwin":cmd=["/usr/bin/caffeinate","-i",*cmd]
            from reporting import Report
            report=Report(job["out"],job["media"],job["start"],job["end"],job["preview"])
            rc=1
            try:
                rc=run_icloud(cmd,job["engine"],env,report) if a.provider=="icloud" else subprocess.call(cmd,env=env)
                return rc
            except KeyboardInterrupt:
                rc=130;raise
            finally:
                report.finish(rc)
                if stage is not None:
                    if rc==0:
                        from archive_index import reconcile
                        result=reconcile(stage,destination)
                        if result["conflicts"]:raise ValueError("Some staged files could not be archived; see recovery folder.")
                    else:print("Incomplete download retained in recovery folder:",stage)
    except KeyboardInterrupt:return 130
    except Exception as e:print("Error:",e,file=sys.stderr);return 1
if __name__=="__main__":
    if sys.argv[1:]==["--version"]:
        print("CloudMediaArchiver "+VERSION);sys.exit(0)
    if sys.argv[1:] in (["help"],["setup"]):
        from accounts import help_me,setup_check,load
        if sys.argv[1]=="help":help_me()
        else:setup_check(load())
        sys.exit(0)
    if len(sys.argv)==1 or sys.argv[1:]==["menu"]:
        from accounts import menu
        try:sys.exit(menu())
        except (KeyboardInterrupt,EOFError):sys.exit(130)
    sys.exit(main())
