"""Finding and launching the Toggl Track desktop app.

The original build hardcoded one path with a literal %USERNAME% in it, which
never expands, so the button could not work. This checks the real install
locations, then any path the user picked in Settings.
"""
import os
import subprocess

EXE = "TogglDesktop.exe"


def candidate_paths(configured=None):
    paths = []
    if configured:
        paths.append(os.path.expandvars(os.path.expanduser(configured)))
    env = os.environ
    local = env.get("LOCALAPPDATA")
    roaming = env.get("APPDATA")
    program_files = env.get("PROGRAMFILES")
    program_files_x86 = env.get("PROGRAMFILES(X86)")
    if local:
        paths += [
            os.path.join(local, "Programs", "TogglDesktop", EXE),
            os.path.join(local, "TogglDesktop", EXE),
        ]
    if roaming:
        paths.append(os.path.join(roaming, "TogglDesktop", EXE))
    for root in (program_files, program_files_x86):
        if root:
            paths += [
                os.path.join(root, "TogglDesktop", EXE),
                os.path.join(root, "Toggl Desktop", EXE),
            ]
    # Where older installs put it (the path the original app assumed).
    home = os.path.expanduser("~")
    paths.append(os.path.join(home, "AppData", "Local", "Programs", "TogglDesktop", EXE))
    return paths


def find_toggl(configured=None):
    for path in candidate_paths(configured):
        if path and os.path.exists(path):
            return path
    return None


def launch(path):
    if os.name != "nt":
        raise OSError("toggl_windows_only")
    subprocess.Popen([path], close_fds=True)
