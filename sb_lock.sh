# Source this: `. ~/toolchain/sb_lock.sh`. Takes the shared build lock on file descriptor 9 and blocks until it is free; released when the script exits.
# The lock file lives in an owner-only folder (XDG_RUNTIME_DIR, else ~/.cache), never in the world-writable /tmp: there another user could plant a
# symlink named like the lock, and `exec 9>` would then truncate whatever it points to. SB_LOCK_DIR overrides the folder (the tests use it).
SB_LOCK_DIR="${SB_LOCK_DIR:-${XDG_RUNTIME_DIR:-$HOME/.cache}/sb_build}"
mkdir -p -m 700 "$SB_LOCK_DIR" || { echo "sb_lock: cannot create $SB_LOCK_DIR" >&2; exit 1; }
[ -O "$SB_LOCK_DIR" ] && [ ! -L "$SB_LOCK_DIR" ] || { echo "sb_lock: $SB_LOCK_DIR is not an owner-only folder of mine" >&2; exit 1; }
chmod 700 "$SB_LOCK_DIR"
[ ! -L "$SB_LOCK_DIR/lock" ] || { echo "sb_lock: $SB_LOCK_DIR/lock is a symlink: refused" >&2; exit 1; }
# ck_run.py already holds this lock for its whole run and passes the descriptor down: reuse it only if it really is this file.
if [ -n "${SB_LOCK_FD:-}" ] && [ "/proc/$$/fd/$SB_LOCK_FD" -ef "$SB_LOCK_DIR/lock" ]; then
  flock "$SB_LOCK_FD"          # same open file as the parent's: returns at once
else
  exec 9>>"$SB_LOCK_DIR/lock"
  flock 9
fi
