# Core — 0.1.0-draft

## 1. Purpose and conformance

MUST denotes a requirement, SHOULD a recommendation with justified exceptions, and MAY an option. The protocol defines the meaning and exchange representation of knowledge. Storage services, authentication, transport, language models and UI are separate responsibilities. Reader, Writer and Maintainer are independent conformance profiles; implementations disclose unsupported features. The v0.1 interoperability target is a local file bundle. Git is optional. No network API is defined.

## 2. Identity and snapshots

Logical identity is `(brain_id, object_id)`, not a path. IDs are 1–64 ASCII lowercase letters, digits or hyphens, starting with a letter or digit. Stable IDs such as UUIDs are recommended. Titles, moves and revisions MUST NOT change identity; retired IDs MUST NOT be reused. Timestamps are RFC 3339 with offsets. Revision is a positive integer that MUST increase for meaningful changes. See [Storage](storage.md) for exchange representation and atomic snapshots.

Compare and sort instants after applying offsets, retaining every fractional second digit. Report unsupported precision explicitly. Distinct instants MUST NOT become ties through rounding.

## 3. Objects

Required common fields: `id`, `type`, `title`, `revision`, `status`, `created_at`, `updated_at`. Optional fields: `language`, `summary`, `tags`, `aliases`, `scope`, `temporal`, `content`, `relations`, `provenance`, `data`, `retention`, `history`, `profiles`, `lifecycle`, `derivation`, `extensions`. Scope describes applicability; see [Lifecycle](lifecycle.md). See [Profiles](profiles.md) and [Derivation](derivation.md) for additional structure. Temporal fields describe observed time and validity, distinct from storage timestamps. Predictions MUST NOT be presented as current facts.

| Type | Meaning |
|---|---|
| record | Original record, event, conversation or observation |
| concept | Organized knowledge or explanation |
| claim | Verifiable claim or hypothesis |
| experience | Experience or lesson |
| decision | Choice, rationale and constraints |
| preference | Preference or policy |
| project | Current state of an activity |
| work | [Published work](extensions/publishing.md) with ordered editions and chapters |
| dataset | Structured data |
| asset | Image, audio, video, model or other media |
| collection | Logical set and presentation definitions |
| page | Ordered composition of object and collection sections |

The type expresses the primary meaning, not an exclusive ontology. Do not create one object for every tiny fact; prefer useful semantic units. Status is `active`, `archived` or `superseded`. A `redirect` is a separate representation of a merged identity, with target and revision but no body. Retired IDs are recorded in manifest `tombstones`, except where privacy erasure requires otherwise. An isolated object is not necessarily invalid.

Use separate IDs when parts need their own references, provenance, sharing, revision or retention. Keep subordinate files with the owner when they share its lifecycle. A heading, file boundary or dataset row alone does not justify another object. Logical links still target object IDs. Use a declared file selector or an edition and chapter ID to locate a part within its owner where supported.

## 4. Content and relations

`content` lists a role (`primary`, `attachment`, `cover`, or the feature-gated [chapter](extensions/publishing.md)), relative path and `media_type`. Markdown is recommended for ordinary knowledge; text, CSV, images, PDF and other types can be declared. Binary content is stored separately. The protocol does not require remote fetching, executing HTML or scripts, traversal outside the bundle, or following symlinks. Readers treat input as untrusted and show metadata plus a reason for unsupported formats. Markdown may use normal relative links, but `relations` is authoritative for logical object links.

Relations are directed `{type,target}` pairs targeting same-brain IDs. Standard vocabulary: `related_to`, `part_of`, `derived_from`, `depends_on`, `supports`, `contradicts`, `supersedes`, `implements`, `references`. Readers derive reverse links; storing duplicate reverse edges is unnecessary. Preserve and display unknown relation types without inventing semantics. `part_of` MUST be acyclic. Redirects MUST resolve directly to a non-redirect live object; chains and cycles are prohibited. [Linked graph](linked-graph.md) allows optional evidence on each pair and defines a separate profile for cross-Brain references. If a source revision differs from the current revision, report unavailable historical content rather than silently substituting current content.

## 5. Provenance and certainty

`provenance` contains `assertion` (`observation`, `statement`, `inference`, `hypothesis`, `opinion`, `mixed`), `review` (`unreviewed`, `confirmed`, `disputed`), sources (object ID or external locator, optional revision/selector), and optional agent. Locators are reference strings, not commands to fetch. Do not invent unavailable originals. Distinguish mixed sources at section level; use claim objects for important independent assertions when appropriate. Provenance is required for `concept`, `claim`, `experience`, `decision`, `preference`, and `project`. Do not confuse external sources, user statements and AI inference. A confirmed review should identify who confirmed what and its basis; it does not guarantee truth. Keeping all raw inputs is not required; collection scope, secrecy, consent and rights take precedence.

## 6. Extensions and compatibility

Match manifest `protocol=brain` and `version=0.1.0-draft`. Do not interpret unknown versions as known ones. Extra data goes under namespaced `extensions` keys (e.g. `org.example:score`). Readers may ignore unsupported optional extensions; writers preserve unknown extensions. If required features are unsupported, refuse writes and explicitly limit reading. JSON Schema validates structure; semantic constraints require separate checks. Conformance is not a guarantee of authentication, encryption or security.

See [Compaction](compaction.md) and [Conformance](conformance.md).

[Compatibility](compatibility.md) defines handling of unclassified originals, unknown optional values, invalid data and unsupported capabilities.

Optional `classifications` records stable category IDs independently of type, profiles, tags and physical paths. See [Classification and taxonomy](taxonomy.md).

A merged identity retained as a redirect MUST NOT be reassigned to a new live object during ordinary maintenance. When merging its destination again, update the redirect to the final target in the same snapshot and increase its revision.

In ordinary maintenance preserve the creation instant and never move the update instant backwards. These constraints apply to continuing non-redirect objects. Resolve timestamps as instants, allowing equivalent offsets. Retarget a redirect only when its previous destination also redirects to the new canonical object in the staged snapshot.

[Entity graph](entity-graph.md) adds optional directed roles using the same pair representation. Store an occurrence on its source and derive incoming links by canonical ID.

[Entity context](entity-context.md) defines provider, implementation, location, seller and configuration roles and an optional `quantity` on transaction items and components.
