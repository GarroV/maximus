"""Verify final owner-facing files, relative links, checksums and archive."""
import hashlib
import json
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

downloads = Path.home() / 'Downloads'
root = downloads / 'MAXIMUS — три варианта платформы'
entry = downloads / 'MAXIMUS — три варианта.html'
archive = downloads / 'MAXIMUS — три комплекта.zip'


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'a' and attrs.get('href'):
            self.links.append(attrs['href'])


assert entry.is_file() and archive.is_file()
broken = []
links = 0
for file in [entry, *root.rglob('*.html')]:
    parser = Links()
    parser.feed(file.read_text())
    for href in parser.links:
        parts = urlsplit(href)
        if parts.scheme or not parts.path:
            continue
        links += 1
        if not (file.parent / unquote(parts.path)).is_file():
            broken.append((str(file.relative_to(downloads)), href))
assert not broken, broken
manifest = json.loads((root / 'manifest.json').read_text())
for file, expected in manifest.items():
    assert hashlib.sha256((root / file).read_bytes()).hexdigest() == expected, file
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    assert len(z.namelist()) == len(manifest) + 1
report = json.loads((root / 'Проверка/результат.json').read_text())
final = json.loads((root / 'Проверка/финальная-проверка.json').read_text())
assert report['passed'] and final['passed']
assert not report['runtimeErrors'] and not report['externalRequests']
print(json.dumps(dict(passed=True, entry=str(entry), archive=str(archive),
                     html_files=1+len(list(root.rglob('*.html'))), local_links=links,
                     archived_files=len(manifest)+1, checksums='matched',
                     main_checks=len(report['tests']), final_checks=len(final['tests']),
                     archive_bytes=archive.stat().st_size), ensure_ascii=False))
