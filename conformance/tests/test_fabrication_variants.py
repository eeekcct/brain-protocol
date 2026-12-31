"""A flat pattern can describe a batch or the leaves of a folding assembly."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from blueprint import BLUEPRINT
from build_index import digest, encoded
from fabrication import FABRICATION
from reproduction import RECIPE
from validate import load, validate


class FabricationVariants(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        example = ROOT/'examples/fabrication/objects'
        self.objects = {key: load(example/key/'object.json') for key in ('design', 'plan', 'sheets')}
        (self.root/'brain.json').write_bytes(encoded(dict(
            protocol='brain', version='0.1.0-draft', id='textiles', title='Felt patterns',
            objects=list(self.objects))))

    def pattern(self, title, pieces, instruction, criterion, seam=''):
        sheet = self.objects['sheets']
        sheet.update(title='Square pattern', content=[
            dict(role='primary', path='square.svg', media_type='image/svg+xml')])
        drawing = (f'<svg xmlns="http://www.w3.org/2000/svg" width="100mm" height="100mm" '
                   f'viewBox="0 0 100 100"><rect width="100" height="100" fill="silver"/>{seam}</svg>')
        pin = dict(object='sheets', revision=1, path='square.svg', sha256=digest(drawing.encode()))
        self.drawing = drawing
        owner = self.objects['design']
        owner.update(title=title, summary=instruction)
        self.blueprint = owner['profiles'][BLUEPRINT]['data'] = dict(
            intent=title, primary='pattern',
            components=[dict(id=k, label=k, resources=['pattern']) for k in pieces],
            specifications=[dict(id='side', label='Square side', value=10, unit='cm', basis='adopted')],
            resources=[dict(id='pattern', role='drawing', label='Cut outline', **pin),
                       dict(id='make', role='recipe', label='Preparation', object='plan', revision=1)])
        self.fabrication = owner['profiles'][FABRICATION]['data'] = dict(
            scope=title, plan='make', datum=dict(origin='Upper left', axes='X right, Y down',
                                                unit='cm', scale='1:1', tolerances='±0.1 cm per edge'),
            parts=[dict(component=k, quantity=n, drawings=['pattern'], dimensions=['side'],
                        geometry='Full square outline', material='1 mm wool felt', finish='Raw edges')
                   for k, n in pieces.items()])
        plan = self.objects['plan']
        plan.update(title=title)
        plan['profiles']['brain:procedure']['data']['steps'] = [
            dict(id='prepare', title=title, instructions=instruction)]
        plan['profiles'][RECIPE]['data'] = dict(
            goal=title, environment=['Scissors and ruler'], inputs=[dict(id='cut', required=True, file=pin)],
            outputs=[dict(id='product', description=title)],
            steps=[dict(step='prepare', inputs=['cut'], outputs=['product'], checks=['inspect'])],
            checks=[dict(id='inspect', output='product', method='Measure and handle', criterion=criterion)])

    def check_bundle(self):
        for key, obj in self.objects.items():
            path = self.root/'objects'/key
            path.mkdir(parents=True)
            if 'provenance' in obj:
                obj['provenance']['sources'] = [dict(locator='Synthetic textile exercise')]
            (path/'object.json').write_bytes(encoded(obj))
        (self.root/'objects/sheets/square.svg').write_bytes(self.drawing.encode())
        self.assertEqual(validate(self.root), 3)

    def test_repeated_one_piece_pattern_without_joints(self):
        self.pattern('Four coasters', {'mat': 4}, 'Cut four separate squares along the outline.',
                     'Four loose squares, each edge 10 ±0.1 cm.')
        self.check_bundle()

    def test_foldable_assembly_with_nested_groups(self):
        self.pattern('Folding swatch book', {'front': 1, 'back': 1},
                     'Cut two squares. Stack them flush and sew down the marked line.',
                     'Two 10 ±0.1 cm squares unfold flat and close flush.',
                     '<path d="M5 0V100" stroke="black" stroke-dasharray="2 2"/>')
        design = self.blueprint
        for leaf in design['components']:
            leaf['parent'] = 'covers'
        design['components'].extend([dict(id='book', label='Book'),
                                     dict(id='covers', label='Cover pair', parent='book')])
        design['connections'] = [{'id': 'seam', 'from': 'front', 'to': 'back', 'label': 'Binding'}]
        self.fabrication['joints'] = [dict(connection='seam', fit='Running stitch 5 mm from left edge.',
                                           motion='Fold from closed to 180° about the seam.')]
        self.objects['plan']['profiles'][RECIPE]['data']['environment'].append('Needle and cotton thread')
        self.check_bundle()
