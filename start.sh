#!/bin/sh
# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
# Astra XO GTA VI Save Editor: run from source on Linux and macOS (on a Mac, start.command calls this file).
#
#   ./start.sh               get the newest version (a git clone only), then start; the page opens in your browser
#   ./start.sh --no-update   start the version that is here (or set GSE_NO_UPDATE=1)
#
# Needs Python 3.11 or newer, curl, and git for updates. The first start makes .venv and installs requirements.txt.
# Keep this window open while you use the editor; Ctrl+C stops it. Guides: docs/LINUX.md and docs/MACOS.md
#
# Everything runs inside main(), so the shell has read the whole file before an update can replace it.

say() { printf '%s\n' "$*"; }
have() { command -v "$1" >/dev/null 2>&1; }
new_enough() { "$1" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)' >/dev/null 2>&1; }
# .venv is usable: its Python is new enough and still finds its own packages. A system upgrade can put a newer Python
# under .venv (python3.12 -> python3.13); the packages installed for the old one are then gone.
# Until the first install has worked, pip is looked at as a whole: a start that was stopped while .venv was being made
# can leave half of pip behind, and then every install fails.
venv_ok() {
  [ -x .venv/bin/python ] && new_enough .venv/bin/python && .venv/bin/python -c 'import pip' >/dev/null 2>&1 || return 1
  [ -e .venv/requirements.done ] || .venv/bin/python -c 'import pip._internal.cli.main' >/dev/null 2>&1
}
# The editor answers on port $1 of this computer.
answers() { curl -fsS -m 2 --noproxy '*' "http://127.0.0.1:$1/api/ping" 2>/dev/null | grep -q 'gta6-save-editor'; }

install_hint() {    # $1: what is missing, in words; then the command that installs it on this system
  say ""
  say "$1"
  if [ "$OS" = "Darwin" ]; then
    say "  brew install python@3.12 git"
  elif have apt-get; then
    say "  sudo apt install python3 python3-venv curl git"
    say "  (Ubuntu 22.04: python3.11 python3.11-venv in place of python3 python3-venv)"
  elif have dnf; then
    say "  sudo dnf install python3 curl git"
  elif have pacman; then
    say "  sudo pacman -S python curl git"
  elif have zypper; then
    say "  sudo zypper install python3 curl git      (openSUSE Leap: python311 in place of python3)"
  else
    say "  Install Python 3.11 or newer (with venv), curl and git with your system's package manager."
  fi
}

# Sets PY to a Python that is new enough. If there is none: says what to install, and fails.
find_python() {
  plain=1
  if [ "$OS" = "Darwin" ]; then
    names="python3.15 python3.14 python3.13 python3.12 python3.11 python3"
    # A Mac without Apple's developer tools: plain python3 is only a stub that opens an install window, so it is not
    # asked anything. Every real Python there has a numbered name too.
    xcode-select -p >/dev/null 2>&1 || plain=0
  else
    names="python3 python3.15 python3.14 python3.13 python3.12 python3.11"
  fi
  PY=""
  for c in $names; do
    [ "$c" = "python3" ] && [ "$plain" = "0" ] && continue
    if have "$c" && new_enough "$c"; then PY=$c; return 0; fi
  done
  old=""
  if [ "$plain" = "1" ] && have python3; then
    old=$(python3 -c 'import sys; print("%d.%d" % sys.version_info[:2])' 2>/dev/null)
  fi
  if [ -n "$old" ]; then
    install_hint "Python $old is too old: the editor needs Python 3.11 or newer."
  else
    install_hint "Python 3.11 or newer was not found: the editor needs it."
  fi
  return 1
}

# Downloads an update (git fetch) and gives up after $1 seconds: a connection that hangs must not keep the editor from
# starting. Without the program "timeout" (macOS has none), and so that Ctrl+C stops the download too.
fetch_updates() {
  fetch=""; watch=""
  trap 'kill $fetch $watch 2>/dev/null; exit 130' INT TERM HUP
  GIT_TERMINAL_PROMPT=0 git fetch -q >/dev/null 2>&1 &
  fetch=$!
  (
    trap 'kill "$nap" 2>/dev/null; exit 0' TERM
    sleep "$1" &
    nap=$!
    wait "$nap"
    kill "$fetch" 2>/dev/null
  ) >/dev/null 2>&1 &
  watch=$!
  wait "$fetch" 2>/dev/null
  got=$?
  trap - INT TERM HUP
  kill "$watch" 2>/dev/null
  wait "$watch" 2>/dev/null
  return "$got"
}

# An update that is cut off while git puts the new files in place (the window is closed, Ctrl+C) leaves old and new files
# mixed, and git then refuses every later update. So the update step first notes where it is going, in
# .git/astraxo-update, and a start that still finds that note finishes the update before anything else.
# Changes of your own are not taken away by this: the note is only made when git itself says that nothing here is in the
# way of the update (nothing_in_the_way), and finishing stops when a file that the update does not change was edited here.
# (A power cut can also damage files that no note knows about: then the fresh copy in the guide helps.)

# git is installed and runs. (On a Mac without Apple's developer tools, git only opens a window that offers to install
# them.)
have_git() { have git && git --version >/dev/null 2>&1; }

# $1 is the full name of a commit: 40 letters and digits (64 in git's newer format).
full_name() {
  case "$1" in
    *[!0-9a-f]*) return 1 ;;
  esac
  [ "${#1}" = "40" ] || [ "${#1}" = "64" ]
}

# Nothing here is in the way of the update to commit $1: this folder is at an older version of the same line, and git,
# asked without changing anything (read-tree -n), can put the new files in place. So no file that the update writes,
# renames or removes was changed here (in the folder or with git add), and nothing of yours lies where it puts a new one.
nothing_in_the_way() {
  git merge-base --is-ancestor HEAD "$1" 2>/dev/null || return 1
  # A file that was only touched (the folder was copied: the same content, a new time) is no change: git looks again
  # first, or its dry run calls such a file "in the way" and the update would go on without its note.
  git update-index -q --refresh >/dev/null 2>&1
  git read-tree -n -m -u HEAD "$1" >/dev/null 2>&1
}

# Ends this start: a half-done update could not be finished. $1: a file with the names of the files of the editor that
# were changed here and are no part of the update, or nothing.
not_finished() {
  say "The update could not be finished here. The editor is not started, because its files may come from two versions."
  if [ -n "$1" ] && [ -s "$1" ]; then
    say "These files of the editor were changed here:"
    sort -u "$1" | head -n 10 | sed 's/^/  /'
    say "Keep a copy of them if you changed them yourself. Then put the editor's files back and start again:"
    say "  git checkout -- ."
    say "Or make a fresh copy of the editor and move your data folder into it: see Updates in $GUIDE"
  else
    say "Was the disk full, or a file of the editor open in another program? Then fix that and start again."
    say "Otherwise make a fresh copy of the editor and move your data folder into it: see Updates in $GUIDE"
  fi
  if [ -n "$1" ]; then rm -f "$1"; fi
  exit 1
}

# Finishes an update that was cut off, or ends this start when that cannot be done. "$@": what this start was given (the
# new launcher gets it). CUT: other words for the cut-off (the update step sets it when git itself gave up halfway).
finish_update() {
  mark=.git/astraxo-update
  [ -e "$mark" ] || return 0
  target=$(head -n 1 "$mark" 2>/dev/null)
  # A note without the full name of a commit was cut off itself. It was on its way to the newest version that was
  # downloaded, as every update is.
  full_name "$target" || target=$(git rev-parse -q --verify '@{u}' 2>/dev/null)
  full_name "$target" || target=""
  if [ -z "$target" ] || git merge-base --is-ancestor "$target" HEAD 2>/dev/null; then
    rm -f "$mark"               # it did get there (or this folder has no place to update from)
    return 0
  fi
  # git's own lock is left behind when git is stopped outright. One that is older than a minute belongs to no git that
  # still runs. A newer one may, so nothing is done under it.
  [ -n "$(find .git -maxdepth 1 -name index.lock -mmin +1 2>/dev/null)" ] && rm -f .git/index.lock
  if [ -e .git/index.lock ]; then
    say "git is at work in this folder, or was stopped a moment ago. Wait a minute, then start again."
    exit 1
  fi
  # .here: every file of the editor that differs here from the version this folder is at, in the folder itself or in
  #        what was given to git (git add).
  # .files: every file that the update writes, renames (the old and the new name) or removes.
  if ! git diff --name-only --no-renames HEAD > "$mark.here" 2>/dev/null \
     || ! git diff --name-only --no-renames --cached HEAD >> "$mark.here" 2>/dev/null \
     || ! git merge-base --is-ancestor HEAD "$target" 2>/dev/null \
     || ! git diff --name-only --no-renames HEAD "$target" > "$mark.files" 2>/dev/null; then
    rm -f "$mark.here" "$mark.files"              # not an update of what is here, or git cannot tell
    say "${CUT:-The last update was cut off.}"
    not_finished ""
  fi
  if [ ! -s "$mark.files" ] || { nothing_in_the_way "$target" && ! grep -qxF -f "$mark.files" "$mark.here"; }; then
    # The update changes no file, or git had not begun to put its files in place (not one of them differs here, and
    # nothing is in its way). So nothing is mixed and there is nothing to finish: the update step that follows does it
    # the normal way, and changes of your own stay.
    rm -f "$mark" "$mark.here" "$mark.files"
    return 0
  fi
  say "${CUT:-The last update was cut off.} Finishing it..."
  grep -vxF -f "$mark.files" "$mark.here" > "$mark.own" 2>/dev/null
  own=$?                        # 1: every file that differs here is one the update changes, so no change of your own
  rm -f "$mark.files" "$mark.here"
  if [ "$own" = "0" ]; then
    not_finished "$mark.own"    # files that the update does not change were changed here: nothing is taken away
  fi
  rm -f "$mark.own"
  if [ "$own" = "1" ] && git reset --hard -q "$target" >/dev/null 2>&1; then
    rm -f "$mark"
    say "Finished. Starting the new version..."
    exec /bin/sh "./$SELF" "$@"
  fi
  not_finished ""
}

main() {
  SELF=$0
  hops=0
  while [ -L "$SELF" ] && [ "$hops" -lt 10 ]; do     # started through a link: work in the folder of the real file
    link=$(readlink "$SELF" 2>/dev/null) || break
    case "$link" in
      /*) SELF=$link ;;
      *) SELF=$(dirname "$SELF")/$link ;;
    esac
    hops=$((hops + 1))
  done
  cd "$(dirname "$SELF")" || exit 1
  SELF=$(basename "$SELF")
  if [ ! -f engine/main.py ]; then
    say "start.sh must stay in the editor's folder: engine/main.py was not found beside it."
    exit 1
  fi
  OS=$(uname -s 2>/dev/null || echo unknown)
  GUIDE=docs/LINUX.md
  [ "$OS" = "Darwin" ] && GUIDE=docs/MACOS.md
  UPDATE=1
  [ "${GSE_NO_UPDATE:-}" = "1" ] && UPDATE=0
  for a in "$@"; do
    case "$a" in
      --no-update) UPDATE=0 ;;
      -h|--help) sed -n '2,8p' "./$SELF" | sed 's/^# \{0,1\}//'; exit 0 ;;
    esac
  done

  # Started with sudo: .venv, the data folder and git's own files would then belong to root, and the next normal start
  # could not write to them. (A root login without sudo, as in a container, only gets a note further down.)
  if [ -n "${SUDO_USER:-}" ] && [ "${SUDO_USER:-}" != "root" ] && [ "$(id -u 2>/dev/null)" = "0" ]; then
    say "Do not start the editor with sudo. Its files would then belong to root, and later starts would fail."
    say "Start it again without sudo."
    say "If it was started with sudo before, first give the folder back to your user:"
    say "  sudo chown -R $SUDO_USER: \"$PWD\""
    exit 1
  fi

  # 1. Updates: a git clone only, and fast-forward only, so changes of your own are never overwritten. Never while the
  #    editor is running: it would get new files under it. Then this start only opens its page again.
  RUNNING=0
  if have curl; then
    if answers "${GSE_PORT:-46606}"; then
      RUNNING=1
    else
      # An editor that was started on another port (GSE_PORT=46700 ./start.sh) noted that port in data/running.json.
      other=$(sed -n 's/.*"port": *\([0-9][0-9]*\).*/\1/p' data/running.json 2>/dev/null | head -n 1)
      if [ -n "$other" ] && [ "$other" != "${GSE_PORT:-46606}" ] && answers "$other"; then
        RUNNING=1
        GSE_PORT=$other
        export GSE_PORT       # the editor's own start then finds that editor and opens its page
      fi
    fi
  fi
  if [ "$RUNNING" = "0" ] && [ -e .git/astraxo-update ]; then
    # also with --no-update: an editor that is half updated is not started
    if have_git; then
      finish_update "$@"
    else
      say "The last update was cut off, and git is needed to finish it. Step 1 of $GUIDE names what to install."
      exit 1
    fi
  fi
  if [ "$RUNNING" = "1" ]; then
    say "The editor is already running. Opening its page..."
  elif [ "$UPDATE" = "1" ] && [ -d .git ] && have_git; then
    say "Checking for updates..."
    before=$(git rev-parse HEAD 2>/dev/null)
    # The download is given up after a minute (GSE_UPDATE_WAIT=300 waits longer); stopping it harms nothing.
    wait_s=${GSE_UPDATE_WAIT:-60}
    case "$wait_s" in ''|*[!0-9]*) wait_s=60 ;; esac
    fetch_updates "$wait_s"
    updated=$?
    if [ "$updated" = "0" ]; then
      # Putting the new files in place is a second, short step. Stopping it in the middle would leave old and new files
      # mixed, so where it is going is noted first: the next start then finishes it (finish_update).
      target=$(git rev-parse -q --verify '@{u}' 2>/dev/null)
      noted=0
      if [ -n "$target" ] && [ "$target" != "$before" ] && nothing_in_the_way "$target"; then
        echo "$target" > .git/astraxo-update
        if [ "$(head -n 1 .git/astraxo-update 2>/dev/null)" = "$target" ]; then
          noted=1
        else
          updated=1             # the note could not be written (a full disk): then the files are not touched either
        fi
      fi
      if [ "$updated" = "0" ]; then
        # Where something is in the way, git refuses by itself and changes nothing. Not with git's own setting
        # merge.autoStash: it would put a change of the user's aside and leave conflict marks in that file, so it is off.
        git -c merge.autoStash=false merge --ff-only -q '@{u}' >/dev/null 2>&1
        updated=$?
        if [ "$updated" != "0" ] && [ "$noted" = "1" ]; then
          # git gave up although nothing was in the way (a full disk, a file it could not replace). If it had already
          # put some of the new files in place, the update is finished now, or the editor is not started.
          CUT="The update stopped halfway."
          finish_update "$@"
        fi
      fi
      rm -f .git/astraxo-update
    fi
    after=$(git rev-parse HEAD 2>/dev/null)
    if [ "$updated" != "0" ]; then
      say "Update skipped (no internet, or files of the editor were changed here: see Updates in $GUIDE)."
      say "Starting the version that is here."
    elif [ "$before" != "$after" ]; then
      say "Updated. Starting the new version..."
      exec /bin/sh "./$SELF" --no-update   # the new launcher takes over
    fi
  elif [ "$UPDATE" = "1" ] && [ ! -e .git ]; then
    say "This copy of the editor does not update itself: it was not made with git clone."
    say "How to get one that does, and keep your data: see Updates in $GUIDE"
  elif [ "$UPDATE" = "1" ] && [ -d .git ] && have git; then
    say "git does not work here, so this start cannot look for updates."
    [ "$OS" = "Darwin" ] && say "On a Mac, git needs Apple's developer tools. Install them with:  xcode-select --install"
  elif [ "$UPDATE" = "1" ] && [ -d .git ]; then
    say "git was not found, so this start cannot look for updates. Step 1 of $GUIDE names what to install."
  elif [ "$UPDATE" = "1" ]; then
    say "This folder is a git worktree, so the editor does not update it by itself. Update it with git pull."
  fi
  say "Editor version: $(sed -n "s/^VERSION = '\([^']*\)'.*/\1/p" engine/app.py | head -n 1)"

  # 2. curl: the editor talks to GarlicSaves through it.
  if ! have curl; then
    install_hint "curl was not found: the editor needs it to reach GarlicSaves."
    exit 1
  fi

  # 3. The editor's own Python environment, in .venv inside this folder. A running editor may be using it: then it is
  #    left as it is.
  if ! venv_ok; then
    if [ -e .venv ] && [ "$RUNNING" = "1" ]; then
      say "The Python environment (.venv) must be made again, and an editor is running."
      say "Stop that editor first (Ctrl+C in its window), then start again."
      exit 1
    fi
    find_python || exit 1
    if [ -e .venv ]; then
      say "The Python environment (.venv) is broken or too old. Making a new one. This takes a minute..."
      rm -rf .venv
    else
      say "First start: making the Python environment (.venv). This takes a minute..."
    fi
    if ! "$PY" -m venv .venv; then
      rm -rf .venv
      case "$PY" in
        python3.*) install_hint "Python could not make the environment. On Debian and Ubuntu it needs one more package: sudo apt install $PY-venv" ;;
        *) install_hint "Python could not make the environment. On Debian and Ubuntu it needs the python3-venv package." ;;
      esac
      exit 1
    fi
  fi
  install=0
  if [ ! -e .venv/requirements.done ]; then
    install=1
  elif [ "$RUNNING" = "0" ] && [ "$(cat requirements.txt)" != "$(cat .venv/requirements.done)" ]; then
    install=1
  fi
  if [ "$install" = "1" ]; then
    say "Installing what the editor needs (requirements.txt)..."
    if .venv/bin/python -m pip install -q --disable-pip-version-check -r requirements.txt; then
      cp requirements.txt .venv/requirements.done
    else
      say ""
      say "The install did not finish (the reason is above). Check your internet connection, then start again."
      say "If it keeps happening, delete the environment and start again:  rm -rf \"$PWD/.venv\""
      exit 1
    fi
  fi

  # The public source has no pictures (2.1.26): they come out of the newest release, once. Without them the editor works too.
  if [ -f tools/get_pictures.py ] && [ "$RUNNING" = "0" ] && ! .venv/bin/python -I tools/get_pictures.py --check >/dev/null 2>&1; then
    .venv/bin/python -I tools/get_pictures.py || true
  fi

  # 4. Linux: the PS5 connects to ports 1004-1006 on this computer (pairing and Upload), and Linux keeps the ports below
  #    1024 for root. One setting allows them for normal users; it is asked for once and kept after a restart.
  if [ "$OS" = "Linux" ] && [ "$RUNNING" = "0" ]; then
    if [ "$(id -u)" = "0" ]; then
      say "Note: you started the editor as root. Its files will belong to root. Next time start it as your own user."
    else
      # GSE_PORT_FILE: for engine/test_platforms.py only (it runs this file against a made-up setting)
      first=$(cat "${GSE_PORT_FILE:-/proc/sys/net/ipv4/ip_unprivileged_port_start}" 2>/dev/null)
      case "$first" in ''|*[!0-9]*) first=0 ;; esac
      if [ "$first" -gt 1004 ]; then
        say ""
        say "One step for Linux, needed once:"
        say "your PS5 connects to ports 1004-1006 on this computer, and Linux keeps the ports below 1024 for root."
        say "These two commands allow the PS5 ports, also after a restart (sudo asks for your password):"
        say "  echo 'net.ipv4.ip_unprivileged_port_start=1004' | sudo tee /etc/sysctl.d/90-astraxo.conf"
        say "  sudo sysctl -w net.ipv4.ip_unprivileged_port_start=1004"
        if [ -t 0 ] && have sudo; then
          printf 'Run them now? [Y/n] '
          read -r answer || answer=n          # no answer can be read: do not run sudo
          case "$answer" in
            n*|N*) say "Skipped. Pairing and Upload will not work until this is done." ;;
            *)
              # first the setting itself, then the file that keeps it: where /etc cannot be written it still works now
              if sudo sysctl -q -w net.ipv4.ip_unprivileged_port_start=1004; then
                if echo 'net.ipv4.ip_unprivileged_port_start=1004' | sudo tee /etc/sysctl.d/90-astraxo.conf >/dev/null; then
                  say "Done."
                else
                  say "Done for now. It could not be saved for after a restart, so this step comes back then."
                fi
              else
                say "That did not work. Pairing and Upload will not work until it is done."
              fi ;;
          esac
        elif [ -t 0 ]; then
          say "sudo was not found here. Become root (su -) and run the two commands without the word sudo."
          say "Until then Pairing and Upload will not work."
        else
          say "Run them in a terminal. Until then Pairing and Upload will not work."
        fi
        say ""
      fi
    fi
  fi

  # 5. Start. The page opens in your browser: http://127.0.0.1:46606
  [ "$RUNNING" = "1" ] || say "Starting the editor. Keep this window open; Ctrl+C stops it."
  exec .venv/bin/python engine/main.py --open
}

main "$@"
