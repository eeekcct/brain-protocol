"""Fabrication inputs, drawing coverage and the scope of independent trials."""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from jsonschema import ValidationError

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from blueprint import BLUEPRINT
from build_index import build, digest, encoded, metadata
from fabrication import FABRICATION, TRIAL
from paged import convert
from reproduction import RECIPE, RUN
from validate import compare, load, validate

EXAMPLE = ROOT / 'examples/fabrication'


class FabricationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = shutil.copytree(EXAMPLE, Path(tmp.name) / 'work')

    def path(self, name):
        return self.root / 'objects' / name / 'object.json'

    def edit(self, name, change, profile=None):
        path = self.path(name)
        obj = load(path)
        change(obj['profiles'][profile]['data'] if profile else obj)
        path.write_bytes(encoded(obj))

    def reject(self, name, change, message=None, profile=None):
        path = self.path(name)
        original = path.read_bytes()
        try:
            self.edit(name, change, profile)
            with self.assertRaisesRegex(ValueError if message else ValidationError, message or '.'):
                validate(self.root)
        finally:
            path.write_bytes(original)

    def report(self):
        result = {}
        validate(self.root, fabrication_report=result)
        return result

    def test_contract_and_coexistence(self):
        for name, profile, companion in (('design', FABRICATION, BLUEPRINT), ('trial', TRIAL, RUN)):
            self.reject(name, lambda o: o['profiles'].pop(companion))
            self.reject(name, lambda o: o['profiles'][profile].update(version=2))
            self.reject(name, lambda d: d.update(verified=True), profile=profile)
        self.reject('trial', lambda d: d.update(isolation=' '), profile=TRIAL)
        for field in ('scale', 'unit', 'origin', 'axes', 'tolerances'):
            self.reject('design', lambda d: d['datum'].pop(field), profile=FABRICATION)
        for field in ('geometry', 'material', 'finish', 'dimensions', 'drawings'):
            self.reject('design', lambda d: d['parts'][0].pop(field), profile=FABRICATION)
        self.reject('design', lambda d: d['parts'][0].update(quantity=0), profile=FABRICATION)
        self.reject('design', lambda d: d['joints'][0].update(motion=''), profile=FABRICATION)
        self.edit('trial', lambda o: o['profiles'].pop(TRIAL))
        self.assertEqual(set(self.report()), {'design'})
        self.edit('design', lambda o: o['profiles'].pop(FABRICATION))
        self.assertEqual(self.report(), {})

    def test_complete_bill_and_dimension_basis(self):
        for field, key in (('parts', 'component'), ('joints', 'connection')):
            self.reject('design', lambda d: d[field].append(d[field][0]), 'duplicate', FABRICATION)
            self.reject('design', lambda d: d[field][0].update({key: 'missing'}), 'coverage', FABRICATION)
        self.reject('design', lambda d: d['parts'].pop(), 'part coverage', FABRICATION)
        self.reject('design', lambda d: d.pop('joints'), 'joint coverage', FABRICATION)
        for ident in ('height', 'unknown'):
            self.reject('design', lambda d: d['parts'][0].update(dimensions=[ident]),
                        'invalid fabrication dimension', FABRICATION)
        for change in (lambda s: s.pop('unit'), lambda s: s.update(basis='estimated')):
            self.reject('design', lambda d: change(d['specifications'][0]), 'dimension', BLUEPRINT)

    def test_primary_and_part_drawings(self):
        self.reject('design', lambda d: d.pop('primary'), 'primary fabrication', BLUEPRINT)
        self.reject('design', lambda d: d['components'][0].pop('resources'), 'not linked', BLUEPRINT)
        self.reject('design', lambda d: d['parts'][0].update(drawings=['cuts']), 'duplicate', FABRICATION)
        self.reject('design', lambda d: d.update(documents=['assembly']), 'pinned fabrication', FABRICATION)
        self.reject('design', lambda d: d.update(plan='sheet'), 'expected fabrication recipe', FABRICATION)
        def unpin(d):
            d['resources'][0].pop('path')
            d['resources'][0].pop('sha256')
        self.reject('design', unpin, 'pinned fabrication', BLUEPRINT)
        for media in ('model/gltf-binary', 'text/x-python', 'application/zip', 'text/csv', 'application/json'):
            self.reject('sheets', lambda o: o['content'][0].update(media_type=media), 'document media')
        sheet = self.path('sheets').with_name('bookend.svg')
        sheet.write_bytes(sheet.read_bytes() + b' ')
        with self.assertRaisesRegex(ValueError, 'digest mismatch'):
            validate(self.root)

    def test_empty_sheet_with_matching_hash_is_not_a_drawing(self):
        self.path('sheets').with_name('bookend.svg').write_bytes(b'')
        self.edit('design', lambda d: d['resources'][0].update(sha256=digest(b'')), BLUEPRINT)
        for name, profile in (('plan', RECIPE), ('trial', RUN)):
            self.edit(name, lambda d: d['inputs'][0]['file'].update(sha256=digest(b'')), profile)
        with self.assertRaisesRegex(ValueError, 'empty fabrication document'):
            validate(self.root)

    def test_plan_must_use_only_the_exact_documents_and_test_all_outputs(self):
        self.edit('trial', lambda o: o.pop('profiles'))
        self.reject('design', lambda d: d.pop('documents'), 'input coverage', FABRICATION)
        self.reject('plan', lambda d: d['inputs'][1].update(required=False), 'required files', RECIPE)
        self.reject('plan', lambda o: o['relations'].append(dict(type='depends_on', target='trial')),
                    'unexpected fabrication plan dependency')
        def extra(d):
            d['inputs'].append(dict(id='generator', required=True, description='Run a script.'))
            d['steps'][0]['inputs'].append('generator')
        self.reject('plan', extra, 'required files', RECIPE)
        # A structurally valid plan can repeat the same file under two local IDs.
        self.reject('plan', lambda d: d['inputs'][1].update(file=d['inputs'][0]['file']),
                    'input coverage', RECIPE)
        def unchecked(d):
            d['outputs'].append(dict(id='spare', description='Offcuts'))
            d['steps'][1]['outputs'].append('spare')
        self.reject('plan', unchecked, 'unchecked fabrication output', RECIPE)

    def test_independent_attempt(self):
        self.reject('trial', lambda o: o['relations'].pop(0), 'missing relation')
        self.reject('trial', lambda d: d['design'].update(object='sheets'), 'requires a fabrication', TRIAL)
        self.reject('trial', lambda d: d['design'].update(revision=2), 'future', TRIAL)
        self.reject('trial', lambda d: d['inputs'][0].update(substitution='Other source'),
                    'substituted', RUN)
        self.reject('trial', lambda d: d['outputs'][0].update(file=d['inputs'][0]['file']),
                    'reused as output', RUN)
        self.edit('plan', lambda o: o.update(revision=2))
        self.reject('trial', lambda d: d['recipe'].update(revision=2), 'plan revision mismatch', RUN)
        self.reject('trial', lambda d: d['inputs'].append(dict(id='other', file=d['inputs'][0]['file'])),
                    'duplicate fabrication input', RUN)
        self.reject('trial', lambda d: d['inputs'].pop(), 'incomplete fabrication inputs', RUN)

    def test_failures_and_interrupted_trials_remain_records(self):
        self.assertEqual(self.report()['trial'], 'reported pass')
        self.edit('trial', lambda d: d['results'][0].update(status='fail', value=5), RUN)
        self.assertEqual(self.report()['trial'], 'reported failure')
        def blocked(d):
            d.update(inputs=[], outputs=[])
            for step in d['steps']:
                step['status'] = 'blocked'
            d['results'] = [dict(check=c['check'], status='not-run') for c in d['results']]
        self.edit('trial', blocked, RUN)
        self.assertEqual(self.report()['trial'], 'incomplete')

    def test_exact_revisions_and_independent_checks(self):
        for name in ('sheets', 'plan', 'design'):
            path = self.path(name)
            original = path.read_bytes()
            self.edit(name, lambda o: o.update(revision=2))
            self.assertEqual(self.report()['trial'], 'unverified')
            if name != 'design':
                self.assertEqual(self.report()['design'], 'unverified')
            self.reject('design', lambda d: d['parts'].pop(), 'part coverage', FABRICATION)
            path.write_bytes(original)
        self.path('sheets').write_bytes(encoded(dict(id='sheets', type='redirect', revision=2, target='trial')))
        self.assertEqual(self.report()['trial'], 'unverified')

    def test_report_only_describes_the_snapshot_being_validated(self):
        report = self.report()
        self.assertEqual(report['trial'], 'reported pass')
        validate(ROOT/'examples/blueprint', fabrication_report=report)
        self.assertEqual(report, {})
        validate(self.root, fabrication_report=report)
        self.assertEqual(report['trial'], 'reported pass')
        self.edit('design', lambda d: d['parts'].pop(), FABRICATION)
        with self.assertRaisesRegex(ValueError, 'part coverage'):
            validate(self.root, fabrication_report=report)
        self.assertEqual(report, {})

    def test_unavailable_design_still_checks_its_exact_recipe(self):
        self.edit('design', lambda o: o.update(revision=2))
        self.edit('design', lambda o: o['profiles'].pop(FABRICATION))
        self.assertEqual(self.report(), {'trial': 'unverified'})

        def extra(plan):
            plan['inputs'].append(dict(id='generator', required=False, description='Generator'))
            plan['steps'][0]['inputs'].append('generator')

        self.reject('plan', extra, 'required files', RECIPE)
        self.reject('plan', lambda o: o['relations'].append(dict(type='depends_on', target='trial')),
                    'unexpected fabrication plan dependency')
        # A later ordinary recipe is not evidence about either missing revision.
        self.edit('plan', lambda o: o.update(revision=2))
        self.edit('plan', extra, RECIPE)
        self.assertEqual(self.report(), {'trial': 'unverified'})
        self.reject('sheets', lambda o: o['content'][0].update(media_type='model/gltf-binary'),
                    'document media')

    def test_cannot_rebind_an_existing_run(self):
        self.edit('design', lambda o: o.update(revision=2))
        self.edit('trial', lambda o: o.update(revision=2))
        self.edit('trial', lambda d: d['design'].update(revision=2), TRIAL)
        with self.assertRaisesRegex(ValueError, 'existing fabrication run'):
            compare(EXAMPLE, self.root)
        self.edit('trial', lambda o: o['profiles'].pop(TRIAL))
        with self.assertRaisesRegex(ValueError, 'existing fabrication run'):
            compare(EXAMPLE, self.root)
        before = self.root.parent / 'original'
        shutil.copytree(self.root, before)
        self.path('trial').write_bytes(encoded(dict(load(EXAMPLE/'objects/trial/object.json'), revision=3)))
        with self.assertRaisesRegex(ValueError, 'existing fabrication run'):
            compare(before, self.root)

    def test_order_independent_and_portable(self):
        manifest = self.root / 'brain.json'
        data = load(manifest)
        data['objects'].reverse()
        manifest.write_bytes(encoded(data))
        self.assertNotIn('profiles', metadata(load(self.path('design')), data))
        build(self.root)
        packed = self.root.parent / 'packed'
        convert(self.root, packed)
        self.assertEqual(compare(self.root, packed), 4)
        result = {}
        validate(packed, fabrication_report=result)
        self.assertEqual(result, self.report())
