"""Collect notices from the same Homebrew kegs used to build the app."""
from pathlib import Path
import shutil
import sys
import tarfile

resources, prefix, qt_source = map(Path, sys.argv[1:])
licenses = resources / 'licenses'
shutil.copy2('resources/install/macos-libraries.txt', resources)
# The Homebrew bottle omits some of the notices in the Qt Base source tree.
with tarfile.open(qt_source) as archive:
    for entry in archive:
        path = Path(entry.name)
        if not entry.isfile() or '..' in path.parts or path.is_absolute():
            continue
        if not ('LICENSE' in path.name or path.name.startswith('COPYING')
                or path.name == 'FTL.TXT'):
            continue
        if len(path.parts) > 2 and path.parts[1] != 'src':
            continue
        target = licenses / 'qtbase' / Path(*path.parts[1:])
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(archive.extractfile(entry).read())

for package in ('qt@5', 'zlib', 'md4c', 'libpng', 'freetype', 'brotli',
                'pcre2', 'zstd', 'glib', 'gettext', 'openssl@3'):
    keg = (prefix / 'opt' / package).resolve()
    if not keg.is_dir():
        continue
    dest = licenses / 'homebrew' / package / keg.name
    dest.mkdir(parents=True, exist_ok=True)
    recipe = keg / '.brew' / (package + '.rb')
    if recipe.is_file():
        shutil.copy2(recipe, dest)
    for file in keg.iterdir():
        if file.is_file() and file.name.upper().startswith(('LICENSE', 'COPYING', 'NOTICE', 'FTL')):
            shutil.copy2(file, dest)
    print(package, keg.name, sorted(f.name for f in dest.iterdir()))
