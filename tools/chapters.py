"""Lossless UTF-8 chapter packing, verification and bounded local reading."""
from hashlib import sha256
from pathlib import Path

MAX_BYTES = 512 * 1024
TARGET_BYTES = 128 * 1024


def pack_chapters(rows, target=TARGET_BYTES, media_type='text/markdown'):
    """Pack ordered (id, title, bytes) inputs without writing a repository."""
    if type(target) is not int or not 1 <= target <= MAX_BYTES:
        raise ValueError('invalid chapter target')
    if media_type not in ('text/markdown', 'text/plain'):
        raise ValueError('unsupported chapter media type')
    files, content, chapters, seen = {}, [], [], set()
    pending, block = [], bytearray()

    def flush():
        if not block:
            return
        data = bytes(block)
        digest = sha256(data).hexdigest()
        # Equal concatenated bytes can have incompatible chapter boundaries.
        # Keep the file digest independent of the writer's layout identity.
        lengths = b''.join(row['length'].to_bytes(4, 'big') for row in pending)
        key = sha256(bytes.fromhex(digest) + lengths).hexdigest()
        path = 'chapters/' + key + ('.md' if media_type == 'text/markdown' else '.txt')
        if path not in files:
            files[path] = data
            content.append(dict(role='chapter', path=path, media_type=media_type,
                                size=len(data), sha256=digest))
        for row in pending:
            row['path'] = path
        pending.clear()
        block.clear()

    for ident, title, body in rows:
        if ident in seen:
            raise ValueError('duplicate chapter ID')
        seen.add(ident)
        if not isinstance(body, bytes) or not 1 <= len(body) <= MAX_BYTES:
            raise ValueError('invalid chapter byte count')
        body.decode('utf-8')
        if len(block) + len(body) > target:
            flush()
        row = dict(id=ident, title=title, offset=len(block), length=len(body))
        pending.append(row)
        chapters.append(row)
        block.extend(body)
    flush()
    if not chapters:
        raise ValueError('empty edition')
    return chapters, content, files


def verified_block(root, manifest, work_id, descriptor):
    from storage import directory
    from validate import within
    path = directory(manifest, work_id) + '/' + descriptor['path']
    file = within(Path(root), path)
    if file.stat().st_size != descriptor['size'] or descriptor['size'] > MAX_BYTES:
        raise ValueError('chapter size mismatch')
    data = file.read_bytes()
    if sha256(data).hexdigest() != descriptor['sha256']:
        raise ValueError('chapter digest mismatch')
    return data


def extract(data, chapter):
    start, length = chapter['offset'], chapter['length']
    if (type(start) is not int or type(length) is not int or start < 0
            or length <= 0 or start + length > len(data)):
        raise ValueError('invalid chapter range')
    body = data[start:start + length]
    body.decode('utf-8')
    return body


def verify_ranges(root, manifest, work, local, ranges):
    for path, descriptor in local.items():
        data = verified_block(root, manifest, work['id'], descriptor)
        end = 0
        for offset, length in sorted(ranges[path]):
            if offset != end:
                raise ValueError('chapter overlap or gap')
            extract(data, dict(offset=offset, length=length))
            end += length
        if end != len(data):
            raise ValueError('unreferenced chapter bytes')


class ChapterReader:
    """Bound to one already authorized snapshot and verified work object."""
    def __init__(self, root, manifest, work):
        self.root, self.manifest, self.work_id = root, manifest, work['id']
        self.blocks = {c['path']: c for c in work.get('content', []) if c['role'] == 'chapter'}
        self.rows = {(edition['id'], c['id']): c for edition in work['data']['editions']
                     for c in edition['chapters'] if 'path' in c}
        self.path, self.data = None, None

    def read(self, edition_id, chapter_id):
        row = self.rows.get((edition_id, chapter_id))
        if row is None:
            raise ValueError('unknown or external chapter')
        path = row['path']
        if path != self.path:
            self.data = verified_block(self.root, self.manifest, self.work_id, self.blocks[path])
            self.path = path
        return extract(self.data, row)
