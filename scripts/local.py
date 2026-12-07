"""Collects the shops that refuse the server (LOCAL in collect.py) from Einat's computer and publishes them with the rest.
Run once a day by the Windows task "Glilot Local Collect". Works in its own copy of the repository, so nothing here depends
on where this file was run from:
  1. brings the code (main) and the published site (site) up to date,
  2. collects the local shops straight into the site's data folder,
  3. commits and pushes the site. The server rewrites the site every night from what is published, so the files stay.
If the server published in between, the push is refused and the whole round is tried again. Log: %LOCALAPPDATA%\\glilot-local\\log.txt"""
import datetime, os, subprocess, sys, time

REPO = "https://github.com/elkayam-ran-einat-beep/glilot.git"
HOME = os.path.join(os.environ["LOCALAPPDATA"], "glilot-local")
CODE, SITE = os.path.join(HOME, "code"), os.path.join(HOME, "site")
GIT = r"C:\Program Files\Git\cmd\git.exe"

def log(m):
    os.makedirs(HOME, exist_ok=True)
    with open(os.path.join(HOME, "log.txt"), "a", encoding="utf-8") as f:
        f.write(f"{datetime.datetime.now():%Y-%m-%d %H:%M} {m}\n")

def git(*args, cwd=None):
    r = subprocess.run([GIT, *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if r.returncode: raise RuntimeError(f"git {' '.join(args)}: {r.stderr.strip()[-400:]}")
    return r.stdout

def fresh_copy():
    if not os.path.isdir(os.path.join(CODE, ".git")):
        os.makedirs(HOME, exist_ok=True); git("clone", "-q", REPO, CODE)
    git("fetch", "-q", "origin", "main", "site", cwd=CODE)
    git("reset", "-q", "--hard", "origin/main", cwd=CODE)
    if not os.path.isdir(SITE):
        git("worktree", "prune", cwd=CODE); git("worktree", "add", "-q", "-f", "--detach", SITE, "origin/site", cwd=CODE)
    git("reset", "-q", "--hard", "origin/site", cwd=SITE)
    git("clean", "-qfd", cwd=SITE)

def main():
    for attempt in range(3):
        try:
            fresh_copy()
            env = dict(os.environ, GLILOT_OUT=os.path.join(SITE, "data"), PYTHONIOENCODING="utf-8")
            out = subprocess.run([sys.executable, os.path.join(CODE, "scripts", "collect.py"), "--local"], env=env, cwd=CODE,
                                 capture_output=True, text=True, encoding="utf-8", errors="replace",
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            for line in (out.stdout + out.stderr).splitlines():
                if line.startswith(("==", "!!")) or "Traceback" in line or "Error" in line: log("   " + line.strip())
            if out.returncode: raise RuntimeError("the collector stopped")
            if not git("status", "--porcelain", cwd=SITE).strip(): log("nothing changed"); return
            git("add", "-A", "data", cwd=SITE)
            git("-c", "user.name=glilot-local", "-c", "user.email=glilot-local@users.noreply.github.com",
                "commit", "-qm", "פורטל גלילות: חנויות שנאספות מהמחשב", cwd=SITE)
            git("push", "-q", "origin", "HEAD:site", cwd=SITE)
            log("published"); return
        except Exception as ex:
            log(f"attempt {attempt + 1}: {ex}")
            time.sleep(120)
    log("gave up for today")

if __name__ == "__main__":
    main()
