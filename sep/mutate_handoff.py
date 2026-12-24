#!/usr/bin/env python3
"""Mutation check for the hand-off hardening: breaks a scratch COPY one way at a time; the named suite must fail. Tests are not changed.
The wrapper's --reap path is never mutated or executed. "no per-file cap" is expected to survive (the size is checked again after reading)."""
import os, shutil, subprocess, sys, tempfile
SRC=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# (name, file, old, new, test)
EXTRA=[("config cache left on","sep/ckrunner/ck-run-gradle","ARGS+=(--no-configuration-cache)\n","\n","test_handoff.py"),
("tree opened while filling","sep/runner/ck_run.py",'    top = [n for n in sb_ws.git','    os.chmod(scratch, 0o2770)\n    top = [n for n in sb_ws.git',"test_ck_run.py"),
("lock not passed down","sep/runner/ck_run.py",'timeout=TIMEOUT, pass_fds=tuple(LOCK_FDS))','timeout=TIMEOUT)',"test_ck_run.py"),
("lock fd trusted blindly","sb_lock.sh",' && [ "/proc/$$/fd/$SB_LOCK_FD" -ef "$SB_LOCK_DIR/lock" ]','',"test_handoff.py"),
("owner deletes old results","sb_build.sh","rm -rf /tmp/resource-loader* $M/tmp;","rm -rf /tmp/resource-loader* $M/tmp $M/out/app/test-results;","test_handoff.py")]
M=[("no O_NOFOLLOW on files","sep/runner/handoff.py","os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK","os.O_RDONLY | os.O_NONBLOCK","test_handoff.py"),
("no O_NOFOLLOW on folders","sep/runner/handoff.py","os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd","os.O_RDONLY | os.O_DIRECTORY, dir_fd=fd","test_handoff.py"),
("no S_ISREG check","sep/runner/handoff.py","not stat.S_ISREG(st.st_mode) or ","stat.S_ISDIR(st.st_mode) or ","test_handoff.py"),
("no per-file cap","sep/runner/handoff.py","or st.st_size > cap ","","test_handoff.py"),
("no count cap","sep/runner/handoff.py"," if copied < max_files else None","","test_handoff.py"),
("no total cap","sep/runner/handoff.py"," or total + len(data) > max_total","","test_handoff.py"),
("no freshness check","sep/runner/handoff.py"," or st.st_mtime < int(newer_than)","","test_handoff.py"),
("any file name","sep/runner/handoff.py","if not NAME.fullmatch(name): continue","pass","test_handoff.py"),
("destination link kept","sep/runner/handoff.py","if os.path.islink(dst) or os.path.isfile(dst): os.remove(dst)","if os.path.isfile(dst) and not os.path.islink(dst): os.remove(dst)","test_handoff.py"),
("build log noclobber off","sb_build.sh",'rm -f "$log"; set -C','set +C','test_handoff.py'),
("compile log noclobber off","sb_compile.sh",'rm -f "$log"; set -C','set +C','test_handoff.py'),
("no linked-folder refusal","sb_build.sh",'[ ! -L "$p" ] ||','true ||','test_handoff.py'),
("wrapper path check weak","sep/ckrunner/ck-run-gradle",'&& [ "$(dirname -- "$SCRATCH")" = "$BUILD/ck-run" ] && [ "$(realpath -e -- "$SCRATCH")" = "$SCRATCH" ]','','test_handoff.py'),
("wrapper no umask","sep/ckrunner/ck-run-gradle","umask 002 ","true ","test_handoff.py"),
("no guard before build","sep/runner/ck_run.py",'        if not runner_clear(): refuse_survivors("before the build")\n        scratch = prepare_tree(role, ws','        scratch = prepare_tree(role, ws',"test_ck_run.py"),
("no guard after build","sep/runner/ck_run.py",'        if not runner_clear(): refuse_survivors("after the build")\n        clog, blog = collect_outputs(clog, blog, None if','        clog, blog = collect_outputs(clog, blog, None if',"test_ck_run.py"),
("no guard after mutant build","sep/runner/ck_run.py",'        if not runner_clear(): refuse_survivors("after the build")\n        clog, blog = collect_outputs(clog, blog, None, rundir)','        clog, blog = collect_outputs(clog, blog, None, rundir)',"test_ck_run.py"),
("no run lock","sep/runner/ck_run.py","    fcntl.flock(fh, fcntl.LOCK_EX)\n","","test_ck_run.py"),
("old copytree back","sep/runner/ck_run.py",'handoff.copy_results(M, os.path.relpath(resdir, M), os.path.join(rundir, "results"), json_newer_than=since)','shutil.copytree(resdir, os.path.join(rundir, "results"), dirs_exist_ok=True)',"test_ck_run.py")]
M+=EXTRA
killed=0
for name,f,old,new,test in M:
    d=tempfile.mkdtemp(prefix="muth_")
    shutil.copytree(SRC+"/sep",d+"/sep",ignore=shutil.ignore_patterns("collected","runs","__pycache__"))
    for s in ("sb_build.sh","sb_compile.sh","sb_compile_tests.sh","sb_lock.sh"): shutil.copy(SRC+"/"+s,d+"/"+s)
    p=d+"/"+f; t=open(p).read()
    if t.count(old)!=1: print("NOT APPLIED",name,t.count(old)); continue
    open(p,"w").write(t.replace(old,new))
    env=dict(os.environ)
    if test=="test_handoff.py": env["HANDOFF_DIR"]=d+"/sep/runner"
    try:
        r=subprocess.run([sys.executable,"-B",d+"/sep/"+test],capture_output=True,text=True,env=env,timeout=400); ok=r.returncode!=0
        why=[l[:90] for l in r.stdout.splitlines() if l.startswith("FAIL")][:1] or [r.stderr.strip().splitlines()[-1][:90] if r.stderr.strip() else ""]
    except subprocess.TimeoutExpired: ok,why=True,["timeout"]
    killed+=ok; print("%-28s %s  %s"%(name,"KILLED" if ok else "SURVIVED",why[0] if ok else ""))
    shutil.rmtree(d,ignore_errors=True)
print("killed %d / %d"%(killed,len(M)))
