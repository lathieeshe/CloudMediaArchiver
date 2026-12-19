"""Consent-based dependency setup. No credentials or media are accessed."""
import os, sys, shutil, subprocess, venv
from pathlib import Path

ROOT=Path.home()/".cloudmediaarchiver"/"tools"
def refresh():
    paths=[ROOT/"python"/("Scripts" if os.name=="nt" else "bin"),Path("/opt/homebrew/bin"),Path("/usr/local/bin")]
    if os.name=="nt":
        for base,sub in [(os.environ.get("ProgramFiles"),"nodejs"),(os.environ.get("ProgramFiles"),"Git/cmd"),(os.environ.get("ProgramFiles"),"Google/Chrome/Application"),(os.environ.get("LOCALAPPDATA"),"Google/Chrome/Application")]:
            if base:paths.append(Path(base)/sub)
    os.environ["PATH"]=os.pathsep.join(str(p) for p in paths if p.is_dir())+os.pathsep+os.environ.get("PATH","")

def run(args):
    print("Running:", " ".join(map(str,args)),flush=True)
    subprocess.run(list(map(str,args)),check=True)

def consent(label):
    return input("Install "+label+" now? [Y/n]: ").strip().lower() in ("","y","yes")

def package(mac,win):
    refresh()
    if sys.platform=="darwin":
        brew=shutil.which("brew")
        if not brew:
            if not consent("Homebrew (official macOS package manager)"):raise ValueError("Homebrew installation declined.")
            # Fetch official installer to a temporary file, not a shell pipe.
            import tempfile, urllib.request
            with tempfile.TemporaryDirectory() as tmp:
                script=Path(tmp)/"install.sh"
                urllib.request.urlretrieve("https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh",script)
                run(["/bin/bash",script])
            refresh();brew=shutil.which("brew")
        if not brew:raise ValueError("Homebrew unavailable. See https://brew.sh/")
        run([brew,"install",*mac])
    elif os.name=="nt":
        if not shutil.which("winget"):raise ValueError("Install Microsoft App Installer from the Microsoft Store, then retry.")
        run(["winget","install","--exact","--id",win,"--source","winget","--accept-source-agreements","--accept-package-agreements"])
    else:raise ValueError("Automatic system packages are supported on Mac and Windows only.")
    refresh()

def python_tool(name):
    ROOT.mkdir(parents=True,exist_ok=True)
    env=ROOT/"python"
    py=env/("Scripts/python.exe" if os.name=="nt" else "bin/python")
    if not py.is_file():venv.EnvBuilder(with_pip=True).create(env)
    run([py,"-m","pip","install",name])
    refresh()

def ensure(provider,photos=False):
    refresh()
    from accounts import default_engine
    if provider=="icloud" and not Path(default_engine("icloud")).is_file():
        if not consent("iCloud Photos Downloader"):return False
        python_tool("icloudpd==1.36.2")
    if provider=="gopro":
        if not shutil.which("node"):
            if not consent("Node.js"):return False
            package(["node"],"OpenJS.NodeJS.LTS")
        node=shutil.which("node")
        if not node:raise ValueError("Node installed but not visible. Restart the launcher.")
        version=subprocess.check_output([node,"--version"],text=True).strip().lstrip("v").split(".")
        if tuple(map(int,version[:2]))<(22,5):raise ValueError("Update Node.js to version 22.5 or newer, then restart.")
        if not Path(default_engine("gopro")).is_file():
            if not shutil.which("git"):
                if not consent("Git"):return False
                package(["git"],"Git.Git")
            if not consent("GoPro bulk downloader from kavisanghavi/gopro-bulk-downloader on GitHub"):return False
            folder=Path.home()/"Tools"/"gopro-bulk-downloader"
            folder.parent.mkdir(parents=True,exist_ok=True)
            if folder.exists():raise ValueError("Existing GoPro helper folder is incomplete. Check it before retrying.")
            run(["git","clone","https://github.com/kavisanghavi/gopro-bulk-downloader.git",folder])
            if (folder/"package.json").is_file():
                npm=shutil.which("npm.cmd" if os.name=="nt" else "npm")
                if not npm:raise ValueError("npm not found; restart launcher.")
                subprocess.run([npm,"ci" if (folder/"package-lock.json").is_file() else "install"],cwd=folder,check=True)
        chrome=Path("/Applications/Google Chrome.app").exists() if sys.platform=="darwin" else bool(shutil.which("chrome"))
        if not chrome:
            if not consent("Google Chrome"):return False
            package(["--cask","google-chrome"],"Google.Chrome")
    if photos and sys.platform=="darwin" and not shutil.which("osxphotos"):
        if not consent("osxphotos for Mac Photos and Shared Albums"):return False
        python_tool("osxphotos")
    return True
