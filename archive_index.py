"""Read-only archive index and exact duplicate verification for staged downloads."""
import hashlib
import os
import sqlite3
import stat
from pathlib import Path
from reporting import VIDEO, PHOTO

HOME=Path.home()/".cloudmediaarchiver"
def connect():
    HOME.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(HOME/"archives.sqlite")
    db.execute("CREATE TABLE IF NOT EXISTS roots(path TEXT PRIMARY KEY)")
    db.execute("CREATE TABLE IF NOT EXISTS files(path TEXT PRIMARY KEY,size INTEGER,mtime INTEGER,ctime INTEGER,dev INTEGER,ino INTEGER,digest TEXT)")
    db.execute("CREATE INDEX IF NOT EXISTS by_size ON files(size)")
    return db

def roots():
    with connect() as db:return [Path(r[0]) for r in db.execute("SELECT path FROM roots ORDER BY path")]

def register(path):
    p=Path(path).expanduser().resolve(strict=True)
    if not p.is_dir():raise ValueError("Choose an existing archive folder.")
    with connect() as db:db.execute("INSERT OR IGNORE INTO roots VALUES (?)",(str(p),))

def unregister(path):
    with connect() as db:db.execute("DELETE FROM roots WHERE path=?",(str(path),))

def signature(p):
    s=p.lstat()
    if not stat.S_ISREG(s.st_mode):raise ValueError("Not a regular file")
    return (s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_dev,s.st_ino)

def digest(p):
    before=signature(p)
    h=hashlib.sha256()
    with p.open("rb") as f:
        for block in iter(lambda:f.read(4*1024*1024),b""):h.update(block)
    if before!=signature(p):raise ValueError("File changed during verification")
    return h.hexdigest()

def media_files(root):
    for directory,dirs,names in os.walk(root,followlinks=False):
        dirs[:]=[d for d in dirs if not d.startswith(".") and not d.endswith(".photoslibrary") and not (Path(directory)/d).is_symlink()]
        for name in names:
            p=Path(directory)/name
            if p.suffix.lower() in VIDEO|PHOTO and not p.is_symlink():yield p

def refresh(db,locations):
    available=[]
    count=0
    for root in locations:
        root=Path(root).resolve()
        if not root.is_dir():
            print("Archive unavailable; not used:",root);continue
        available.append(root)
        for p in media_files(root):
            try:
                sig=signature(p)
                db.execute("INSERT INTO files VALUES (?,?,?,?,?,?,NULL) ON CONFLICT(path) DO UPDATE SET size=excluded.size,mtime=excluded.mtime,ctime=excluded.ctime,dev=excluded.dev,ino=excluded.ino,digest=CASE WHEN files.size=excluded.size AND files.mtime=excluded.mtime AND files.ctime=excluded.ctime AND files.dev=excluded.dev AND files.ino=excluded.ino THEN files.digest ELSE NULL END",(str(p),*sig))
                count+=1
            except (OSError,ValueError):continue
    db.commit()
    return available,count

def match(db,p,available):
    sig=signature(p)
    candidates=[]
    for row in db.execute("SELECT path,size,mtime,ctime,dev,ino,digest FROM files WHERE size=?",(sig[0],)):
        other=Path(row[0])
        if other==p or not any(other.is_relative_to(root) for root in available):continue
        try:
            if other.resolve()!=other or signature(other)!=tuple(row[1:6]):continue
            candidates.append((other,row))
        except (OSError,ValueError):continue
    if not candidates:return None
    wanted=digest(p)
    for other,row in candidates:
        try:
            # Re-read even cached candidates before suppressing a new copy.
            actual=digest(other)
            db.execute("UPDATE files SET digest=? WHERE path=?",(actual,str(other)))
            if actual==wanted and signature(p)==sig and signature(other)==tuple(row[1:6]):return other
        except (OSError,ValueError):continue
    return None

def reconcile(stage,destination):
    """Only touch files in our private staging folder. Preserve all existing archives.
    Keep exact duplicates in staging until a user explicitly elects to remove them.
    """
    stage=Path(stage).resolve()
    destination=Path(destination).resolve()
    stats=dict(duplicates=0,bytes=0,kept=0,conflicts=0)
    with connect() as db:
        available,count=refresh(db,[destination,*roots()])
        print("Archive files indexed:",count,flush=True)
        for p in list(media_files(stage)):
            try:
                existing=match(db,p,available)
                if existing:
                    stats["duplicates"]+=1;stats["bytes"]+=p.stat().st_size
                    print("Exact duplicate retained in staging:",p.name,"matches",existing,flush=True)
                    continue
                target=destination/p.relative_to(stage)
                target.parent.mkdir(parents=True,exist_ok=True)
                if not target.parent.resolve().is_relative_to(destination):raise ValueError("Destination escapes archive")
                # Hard link is atomic and never overwrites. Stage is on the same volume.
                base=target
                i=1
                while True:
                    try:os.link(p,target);break
                    except FileExistsError:
                        target=base.with_name(f"{base.stem}-archive-{i}{base.suffix}");i+=1
                p.unlink()
                stats["kept"]+=1
                sig=signature(target)
                db.execute("INSERT OR REPLACE INTO files VALUES (?,?,?,?,?,?,NULL)",(str(target),*sig))
                if destination not in available:available.append(destination)
            except (OSError,ValueError) as e:
                stats["conflicts"]+=1;print("Retained staged file:",p,e)
        db.commit()
    print("Exact duplicates:",stats["duplicates"],"| Unique files archived:",stats["kept"],"| Unresolved:",stats["conflicts"])
    print("Potential duplicate storage saved:",f"{stats['bytes']/1024**3:.3f} GiB (duplicates still retained in staging)")
    print("Staging folder (review before removing):",stage)
    return stats
