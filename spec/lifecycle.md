# Knowledge lifecycle — 0.1.0-draft

Optional lifecycle.maturity describes organization, not factual confidence or user mastery: fragment (unorganized), draft (partially organized), established (coherent with evidence and scope), synthesized (integrated). Movement in either direction is permitted. No maturity change alone authorizes compaction.

verified_at records the most recent substantive verification, not formatting or ingestion time. It MUST NOT be after updated_at; review_due, if present with verified_at, MUST NOT precede it. review_on lists triggers for reconsideration. An elapsed review_due identifies a review candidate, not falsehood, deletion permission or a guaranteed revalidation schedule. Unknown dates remain absent. Retain uncertainty and conflicting evidence.

scope may be a descriptive string or a structured object with required subject and optional versions (exact labels, not interpreted version ranges), environment and context. Missing scope information is unknown, not universal. Merge only when meaning and applicability are compatible; an exact label match is insufficient proof. Prefer separate claims or explicit scope when versions or environments differ. Tags and aliases can be consolidated when equivalent, never solely by spelling similarity.
