"""Regression checks for the V5 nut-pocket support analysis."""
import json
import unittest

import numpy as np

from slicer_check_v5 import ROOT, analyse, pocket_regions


class PocketSupportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        manifest = json.loads((ROOT / 'manifest.json').read_text(encoding='utf-8'))
        cls.carrier = manifest['parts']['carrier']
        cls.installed_to_print = np.linalg.inv(cls.carrier['print_to_installed'])
        cls.regions = pocket_regions()

    def analyse_support(self, axis, start, end, z, width=0.42, layer_height=0.20, roof_down=False):
        bed_x, bed_y = 36.75, 63.7
        size_x, size_y = self.carrier['print_size_mm'][:2]

        def bed_position(point):
            x, y = point
            px, py = (self.installed_to_print @ (x, -y, z, 1))[:2]
            return f'X{bed_x + px:.6f} Y{bed_y + py:.6f}'

        if layer_height is None:
            layer_comments = f'; CHANGE_LAYER\n; Z_HEIGHT: {z - 0.2}\n; CHANGE_LAYER\n; Z_HEIGHT: {z}'
        else:
            layer_comments = f'; CHANGE_LAYER\n; Z_HEIGHT: {z}\n; LAYER_HEIGHT: {layer_height}'
        gcode = f"""G90
{layer_comments}
; FEATURE: Outer wall
; LINE_WIDTH: 0.42
G0 X{bed_x} Y{bed_y}
G1 X{bed_x + size_x} Y{bed_y + size_y} E1
; FEATURE: Support interface
; LINE_WIDTH: {width}
G0 {bed_position(start)}
G1 {bed_position(end)} E1
"""
        carrier = self.carrier
        if roof_down:
            transform = np.asarray(carrier['print_to_installed']).copy()
            transform[2, 2:4] = [-1.0, 31.4]
            carrier = dict(carrier, print_to_installed=transform)
        _, result = analyse(gcode, carrier, {axis: self.regions[axis]})
        return result['nut_pocket_support'][axis]

    def test_h3_crossing_with_midpoint_outside_bore(self):
        # The review's H3 path crosses Y 3.25 to 6.75. Its midpoint is at Y 7.5.
        start, end = (192, 3), (192, 12)
        centerline = self.analyse_support('H3', start, end, z=1.10, width=0)
        self.assertAlmostEqual(centerline['screw_hole_mm'], 3.50)
        bead = self.analyse_support('H3', start, end, z=1.10)
        self.assertAlmostEqual(bead['screw_hole_mm'], 3.92)
        self.assertEqual(bead['pocket_and_slot_mm'], 0)
        self.assertEqual(bead['print_z_mm'], [1.1, 1.1])

    def test_h3_slot_crossing_with_midpoint_beyond_mouth(self):
        result = self.analyse_support('H3', (192, 8), (192, 13), z=5.20)
        self.assertAlmostEqual(result['pocket_and_slot_mm'], 1.81, places=6)
        self.assertEqual(result['screw_hole_mm'], 0)

    def test_roof_down_slot_uses_the_same_source_height_interval(self):
        source_z = 5.2
        roof_down_z = 31.4 - (source_z - 0.2)
        result = self.analyse_support('H3', (192, 8), (192, 13), z=roof_down_z, roof_down=True)
        self.assertAlmostEqual(result['pocket_and_slot_mm'], 1.81, places=6)
        self.assertEqual(result['screw_hole_mm'], 0)

    def test_well_and_slot_overlap_is_counted_once(self):
        result = self.analyse_support('H3', (192, 4), (192, 6), z=3.0, layer_height=None)
        self.assertAlmostEqual(result['pocket_and_slot_mm'], 2.0)
        self.assertEqual(result['screw_hole_mm'], 0)

    def test_gable_uses_layer_thickness(self):
        start, end = (193.2, 8), (193.2, 9)
        thin = self.analyse_support('H3', start, end, z=6.4, width=0, layer_height=0.10)
        thick = self.analyse_support('H3', start, end, z=6.4, width=0, layer_height=0.40)
        self.assertEqual(thin['pocket_and_slot_mm'], 0)
        self.assertAlmostEqual(thick['pocket_and_slot_mm'], 1.0)

    def test_h4_deck_support_stops_short_of_actual_slot_mouth(self):
        result = self.analyse_support('H4', (186.262, 105.948), (186.262, 106.052), z=6.40)
        self.assertEqual(result['pocket_and_slot_mm'], 0)
        grazing = self.analyse_support('H4', (186.33, 105.948), (186.33, 106.052), z=6.40)
        self.assertAlmostEqual(grazing['pocket_and_slot_mm'], 0.104, places=6)

    def test_short_overlap_is_reported_without_rounding_to_zero(self):
        result = self.analyse_support('H3', (192, 5), (192.04, 5), z=1.10)
        self.assertAlmostEqual(result['screw_hole_mm'], 0.04)


if __name__ == '__main__':
    unittest.main()
