"""usage: link_headers.py SOURCE FOLDER [EXCLUDED...]   links every header below SOURCE into one flat folder, as WebKit's own build does

Headers in a folder called EXCLUDED belong to other systems and are left out. A name that is left twice stops the run."""
import os, sys

source, folder, *excluded = sys.argv[1:]
found = {}
for place, folders, files in os.walk(source, followlinks=True):
    folders[:] = sorted(name for name in folders if name not in excluded)
    for name in files:
        if name.endswith('.h') and os.path.join(place, name) not in excluded:
            found.setdefault(name, []).append(os.path.join(place, name))

twice = {name: paths for name, paths in found.items() if len(paths) > 1}
if twice:
    raise SystemExit('\n'.join(f'{name} exists twice: {", ".join(paths)}' for name, paths in twice.items()))

os.makedirs(folder, exist_ok=True)
for name, (path,) in found.items():
    link = os.path.join(folder, name)
    if os.path.lexists(link):
        os.remove(link)
    os.symlink(os.path.abspath(path), link)
print(f'{len(found)} headers in {folder}')
