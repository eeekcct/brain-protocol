import copy
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from jsonschema import ValidationError

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from build_index import encoded
from validate import check_plan, compare, load, validate


class Maintenance(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = shutil.copytree(ROOT/'examples/demo', Path(tmp.name)/'base')
        self.stage = shutil.copytree(self.base, Path(tmp.name)/'stage')
        self.plan = load(ROOT/'examples/archive-plan.json')
        self.change = self.plan['changes'][0]

    def edit(self, key, *, base=False, **fields):
        p = (self.base if base else self.stage)/'objects'/key/'object.json'
        p.write_bytes(encoded(dict(load(p), **fields)))

    def test_archive_plan_and_base(self):
        self.edit('learning', revision=2, status='archived')
        self.assertEqual(compare(self.base, self.stage, plan=self.plan, base_id='synthetic-base-1'), 10)
        with self.assertRaisesRegex(ValueError, 'base mismatch'):
            compare(self.base, self.stage, plan=self.plan, base_id='other')
        self.change['targets'][0]['expected_revision'] = 2
        with self.assertRaisesRegex(ValueError, 'revision mismatch'):
            check_plan(self.plan, self.base)

    def test_archive_not_applied_and_unplanned_change(self):
        with self.assertRaisesRegex(ValueError, 'still visible'):
            compare(self.base, self.stage, plan=self.plan)
        self.edit('learning', revision=2, status='archived')
        self.edit('storage', revision=3, title='Unplanned')
        with self.assertRaisesRegex(ValueError, 'unplanned object'):
            compare(self.base, self.stage, plan=self.plan)

    def test_cannot_relabel_archive_as_revise(self):
        self.edit('learning', revision=2, status='archived')
        self.change.update(operation='revise')
        with self.assertRaisesRegex(ValueError, 'requires archive'):
            compare(self.base, self.stage, plan=self.plan)

    def test_denied_or_unspecified_operation(self):
        self.change.update(operation='purge')
        check_plan(self.plan)
        with self.assertRaisesRegex(ValueError, 'denied'):
            check_plan(self.plan, self.base)
        policy = self.base/'maintenance.json'
        p = load(policy)
        del p['operations']['archive']
        policy.write_bytes(encoded(p))
        self.change.update(operation='archive')
        with self.assertRaisesRegex(ValueError, 'denied'):
            check_plan(self.plan, self.base)

    def test_missing_sources_and_future_revision(self):
        for src in (dict(object='missing'), dict(object='storage', revision=3)):
            self.change.update(sources=[src])
            with self.assertRaisesRegex(ValueError, 'missing base|future plan'):
                check_plan(self.plan, self.base)

    def test_merge_destination_and_actual_redirect(self):
        self.change.update(operation='merge', destination='storage')
        with self.assertRaises(ValidationError):
            check_plan(self.plan)
        self.change['targets'].append(dict(id='storage',expected_revision=2))
        self.change['destination']='invalid'
        with self.assertRaisesRegex(ValueError, 'destination'):
            check_plan(self.plan)
        self.change['destination']='storage'
        self.assertEqual(check_plan(self.plan, self.base), ['merge'])
        with self.assertRaisesRegex(ValueError, 'did not redirect'):
            compare(self.base, self.stage, plan=self.plan)

    def test_references_across_changes(self):
        other = copy.deepcopy(self.change)
        other['targets'][0]['expected_revision'] = 2
        self.plan['changes'].append(other)
        with self.assertRaisesRegex(ValueError, 'conflicting expected'):
            check_plan(self.plan)

    def test_transfer_destination_and_duplicate_units(self):
        unit = dict(object='learning', unit=dict(kind='pointer', selector='/title'),
                    reason='synthetic', disposition='transferred')
        self.change.update(operation='compact', units=[unit])
        with self.assertRaises(ValidationError):
            check_plan(self.plan)
        unit['destination'] = 'missing'
        with self.assertRaisesRegex(ValueError, 'outside targets'):
            check_plan(self.plan)
        unit['destination'] = 'storage'
        self.change['targets'].append(dict(id='storage',expected_revision=2))
        self.assertEqual(check_plan(self.plan, self.base), ['compact'])
        self.plan['changes'].append(copy.deepcopy(self.change))
        with self.assertRaisesRegex(ValueError, 'duplicate affected'):
            check_plan(self.plan)

    def test_retained_unit_must_survive(self):
        unit = dict(object='learning', unit=dict(kind='pointer', selector='/title'),
                    reason='synthetic', disposition='retained')
        self.change.update(operation='compact', units=[unit])
        self.edit('learning', title='Changed', revision=2)
        with self.assertRaisesRegex(ValueError, 'retained unit changed'):
            compare(self.base, self.stage, plan=self.plan)

    def test_history_bounds_even_when_mode_unchanged(self):
        h = {'mode':'full','reduced':False,'from':'2025-01-01T00:00:00Z','until':'2025-12-31T00:00:00Z'}
        self.edit('learning',base=True,history=h)
        for key, value in [('from','2025-01-02T00:00:00Z'), ('until','2025-12-20T00:00:00Z'),
                           ('from', None)]:
            changed = h.copy()
            if value:
                changed[key] = value
            else:
                del changed[key]
            self.edit('learning',history=changed,revision=2)
            with self.assertRaisesRegex(ValueError, 'coverage'):
                compare(self.base, self.stage)
            self.edit('learning',history=dict(changed, reduced=True),revision=2)
            self.assertEqual(compare(self.base, self.stage),10)
        self.edit('learning', history={**h, 'from':'2025-01-01T09:00:00+09:00'},revision=2)
        self.assertEqual(compare(self.base,self.stage),10)

    def test_narrowing_requires_the_affected_objects_compaction_plan(self):
        before = {'mode': 'full', 'reduced': True, 'until': '2026-01-31T00:00:00Z'}
        self.edit('learning', base=True, history=before)
        self.edit('learning', history=dict(before, until='2026-01-10T00:00:00Z'), revision=2)
        self.change.update(operation='revise')
        with self.assertRaisesRegex(ValueError, 'compact plan'):
            compare(self.base, self.stage, plan=self.plan)
        unit = dict(object='learning', unit=dict(kind='pointer', selector='/history/until'),
                    disposition='authorized_loss', reason='Synthetic review case')
        self.change.update(operation='compact', units=[unit])
        review = []
        self.assertEqual(compare(self.base, self.stage, plan=self.plan, review_required=review), 10)
        self.assertEqual(review, ['authorized_loss', 'compact'])
        for root in (self.base, self.stage):
            policy = load(root/'maintenance.json')
            policy['operations']['compact'] = 'deny'
            (root/'maintenance.json').write_bytes(encoded(policy))
        with self.assertRaisesRegex(ValueError, 'denied'):
            compare(self.base, self.stage, plan=self.plan)

    def test_extending_coverage_does_not_require_compaction(self):
        before = {'mode': 'full', 'reduced': False, 'until': '2026-01-01T00:00:00Z'}
        self.edit('learning', base=True, history=before)
        self.edit('learning', history=dict(before, until='2026-01-10T00:00:00Z'), revision=2)
        self.change.update(operation='revise')
        self.assertEqual(compare(self.base, self.stage, plan=self.plan), 10)

    def test_protected_primary_text_keeps_its_reading_order(self):
        for root in (self.base, self.stage):
            folder = root/'objects/source-01'
            (folder/'end.md').write_bytes(b'last')
            obj = load(folder/'object.json')
            obj['content'].append(dict(role='primary', path='end.md', media_type='text/markdown'))
            if root == self.stage:
                obj['content'].reverse()
                obj['revision'] += 1
            (folder/'object.json').write_bytes(encoded(obj))
        with self.assertRaisesRegex(ValueError, 'primary content reordered'):
            compare(self.base, self.stage)

    def test_registration_and_update_instants(self):
        self.edit('learning', revision=2, created_at='2024-01-01T00:00:00Z')
        with self.assertRaisesRegex(ValueError, 'creation instant'):
            compare(self.base, self.stage)
        self.edit('learning', base=True, updated_at='2026-02-01T00:00:00Z')
        self.edit('learning', created_at='2026-01-01T09:00:00+09:00')
        with self.assertRaisesRegex(ValueError, 'update instant'):
            compare(self.base, self.stage)

    def test_no_unrelated_redirect_retarget(self):
        self.edit('pv-note', target='source-01',revision=3)
        validate(self.stage)
        with self.assertRaisesRegex(ValueError, 'without a corresponding merge'):
            compare(self.base,self.stage)

    def test_replacement_preserves_distinct_identity_and_link(self):
        self.change.update(operation='supersede', destination='storage')
        self.change['targets'].append(dict(id='storage', expected_revision=2))
        self.edit('learning', status='superseded', revision=2)
        with self.assertRaisesRegex(ValueError, 'supersedes link'):
            compare(self.base, self.stage, plan=self.plan)
        self.edit('storage', revision=3, relations=[dict(type='supersedes', target='learning')])
        self.assertEqual(compare(self.base, self.stage, plan=self.plan), 10)
