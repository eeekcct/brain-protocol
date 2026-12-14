// Independent, read-only probe for the synthetic paging vectors.
import { readFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { join } from 'node:path'
import assert from 'node:assert/strict'

const [root, id, collection, projection, pos] = process.argv.slice(2)
const hash = data => createHash('sha256').update(data).digest('hex')
const manifest = JSON.parse(readFileSync(join(root, 'brain.json')))
assert(manifest.required_features.includes('brain:paging-v1'))

function read(path, ref) {
  const bytes = readFileSync(join(root, path))
  assert.equal(bytes.length, ref.size)
  assert.equal(hash(bytes), ref.sha256)
  return JSON.parse(bytes)
}

function page(kind, ref) {
  const digest = ref.sha256
  const node = read(`_pages/${digest.slice(0, 2)}/${digest}.json`, ref)
  assert.equal(node.kind, kind)
  assert.equal(ref.count, node.items?.length ?? Object.values(node.children).reduce((n, child) => n + child.count, 0))
  return node
}

function lookup(kind, key, getKey) {
  let ref = manifest.pages[kind]
  const route = hash(key)
  for (let depth = 0; depth <= 64; depth++) {
    const node = page(kind, ref)
    if (node.items) return node.items.find(row => getKey(row) === key)
    ref = node.children[route[depth]]
    if (!ref) return undefined
  }
  throw Error('unexpected depth')
}

function nth(ref, offset) {
  const node = page('rows', ref)
  if (node.items) return node.items[offset].row.id
  for (const child of node.children) {
    if (offset < child.count) return nth(child, offset)
    offset -= child.count
  }
  throw Error('out of range')
}

const member = lookup('members', id, x => x.id)
const obj = read(`${member.root ?? 'objects'}/${id}/object.json`, member)
const catalog = lookup('catalogs', collection + '/' + projection, x => x.collection + '/' + x.projection)
console.log(JSON.stringify([obj.id, obj.title, catalog.rows.count, nth(catalog.rows, Number(pos))]))
