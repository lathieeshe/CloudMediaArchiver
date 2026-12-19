"""Conservative download reporting: distinguish observed files from engine messages."""
import datetime as dt
import os
from pathlib import Path
import re
import time

VIDEO={".mov",".mp4",".m4v",".avi",".mkv",".mts",".m2ts",".3gp",".mpg",".mpeg",".hevc",".360"}
PHOTO={".jpg",".jpeg",".heic",".heif",".png",".gif",".tif",".tiff",".dng",".raw",".bmp",".webp",".cr2",".cr3",".nef",".arw",".gpr"}

def snapshot(root,media,start,end):
    files={}
    root=Path(root)
    for directory,dirs,names in os.walk(root):
        dirs[:]=[d for d in dirs if not d.startswith(".") and d!="_TraditionalSharedAlbums" and d!="_SharedLibraries"]
        for name in names:
            p=Path(directory)/name
            suffix=p.suffix.lower()
            if not (suffix in VIDEO and media!="Photos" or suffix in PHOTO and media!="Videos"):continue
            dates=[part for part in p.relative_to(root).parts[:-1] if re.fullmatch(r"\d{4}-\d{2}-\d{2}",part)]
            if not dates or not start<=dates[-1]<=end:continue
            try:
                if not p.is_symlink():files[str(p)]=p.stat().st_size
            except OSError:pass
    return files

def elapsed(seconds):
    return str(dt.timedelta(seconds=int(seconds)))

class Report:
    def __init__(self,root,media,start,end,preview):
        self.root=Path(root)
        self.media,self.start,self.end,self.preview=media,start,end,preview
        self.before=snapshot(root,media,start,end)
        self.started=time.monotonic()
        self.planned=set()
        self.skipped=set()
        self.scanned=None
        self.bypass=False
    def observe(self,line):
        m=re.search(r"\[DRY RUN\]\s+Would download\s+(.+)",line)
        if m:self.planned.add(m.group(1).strip())
        m=re.search(r"(?:already exists|already downloaded):?\s+(.+)",line,re.I)
        if m:self.skipped.add(m.group(1).strip())
        m=re.search(r"(\d+)/(\d+)\s+\[",line)
        if m:self.scanned=(int(m.group(1)),int(m.group(2)))
    def finish(self,rc):
        after=snapshot(self.root,self.media,self.start,self.end)
        added={p:n for p,n in after.items() if p not in self.before}
        changed=[p for p in after if p in self.before and after[p]!=self.before[p]]
        print("\n"+"="*48)
        print("PREVIEW SUMMARY" if self.preview else "DOWNLOAD SUMMARY")
        print("="*48)
        print("Status:", "Finished" if rc==0 else f"Stopped or failed (exit {rc})")
        print("Elapsed:",elapsed(time.monotonic()-self.started))
        if self.scanned:print("Library entries scanned:",f"{self.scanned[0]:,} / {self.scanned[1]:,}")
        print("Existing local media in selected dated folders:",f"{len(self.before):,}")
        if self.preview:
            print("New download paths reported:",f"{len(self.planned):,}" if self.planned else "Not reported / none observed")
            print("Actual download requested: No")
        else:
            print("New media files observed on disk:",f"{len(added):,}")
            print("  Videos:",sum(Path(p).suffix.lower() in VIDEO for p in added))
            print("  Photos:",sum(Path(p).suffix.lower() in PHOTO for p in added))
            print("  New file size:",f"{sum(added.values())/1024**3:.3f} GiB")
        if self.skipped:print("Already-existing paths explicitly reported by engine:",len(self.skipped))
        if changed:print("Existing files with size changes:",len(changed))
        if self.preview and added:print("WARNING: unexpected new media observed during preview:",len(added))
        if self.bypass:print("WARNING: indexing bypass used; archive completeness unverified.")
        print("Destination:",self.root)
        print("Local counts use dated folders, not verified cloud identity matches.")
        print("="*48,flush=True)
