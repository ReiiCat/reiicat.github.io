"""Validate and build the dependency-free GitHub Pages site (Python 3)."""
import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import shutil
from urllib.parse import unquote, urlsplit
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / '_site'
SITE_FILES = ('index.html', 'styles.css', 'script.js', 'config.js', '.nojekyll')


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.references = []
        self.ids = set()
        self.fragments = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            if attrs['id'] in self.ids:
                raise ValueError(f'Duplicate HTML ID: {attrs["id"]}')
            self.ids.add(attrs['id'])
        for key in ('href', 'src', 'poster'):
            value = attrs.get(key, '')
            if value.startswith('#'):
                self.fragments.append(value[1:])
            elif value:
                self.references.append(value)


def build():
    page = Page()
    page.feed((ROOT / 'index.html').read_text(encoding='utf-8'))
    css = (ROOT / 'styles.css').read_text(encoding='utf-8')
    references = page.references + [
        value.strip(' \t\r\n\'"') for value in re.findall(r'url\(([^)]+)\)', css)
    ]
    config = (ROOT / 'config.js').read_text(encoding='utf-8')
    video = re.search(r'backgroundVideo\s*:\s*[\'"]([^\'"]*)[\'"]', config)
    if video and video[1]:
        references.append(video[1])
    for reference in references:
        url = urlsplit(reference)
        if url.scheme or url.netloc:
            continue
        path = (ROOT / unquote(url.path)).resolve()
        if not path.is_relative_to(ROOT) or not path.is_file():
            raise ValueError(f'Missing or invalid local resource: {reference}')
    for fragment in page.fragments:
        if fragment not in page.ids:
            raise ValueError(f'Broken fragment: #{fragment}')

    # Delete only the generated directory at the exact workspace path.
    if OUTPUT.is_symlink() or OUTPUT.resolve() != ROOT / '_site':
        raise ValueError('Unsafe build output path')
    if OUTPUT.exists():
        shutil.rmtree(OUTPUT)
    OUTPUT.mkdir()
    for name in SITE_FILES:
        shutil.copy2(ROOT / name, OUTPUT / name)
    shutil.copytree(ROOT / 'assets', OUTPUT / 'assets')
    files = [path for path in OUTPUT.rglob('*') if path.is_file()]
    return {'output': str(OUTPUT), 'files': len(files),
            'bytes': sum(path.stat().st_size for path in files),
            'video_configured': bool(video and video[1])}


def release_zip():
    destination = ROOT / 'Reiicat-github-pages.zip'
    names = (*SITE_FILES, '.gitignore', 'README.md', 'ASSETS.md', '.github/workflows/pages.yml')
    files = [ROOT / name for name in names]
    files += [path for folder in ('assets', 'scripts')
              for path in (ROOT / folder).rglob('*') if path.is_file() and path.suffix != '.pyc']
    with zipfile.ZipFile(destination, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, path.relative_to(ROOT).as_posix())
    with zipfile.ZipFile(destination) as archive:
        if archive.testzip() is not None:
            raise ValueError('Invalid release archive')
    return str(destination)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--zip', action='store_true', help='Also create a project release ZIP')
    args = parser.parse_args()
    result = build()
    if args.zip:
        result['archive'] = release_zip()
    print(json.dumps(result, indent=2))
