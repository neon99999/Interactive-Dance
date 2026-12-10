"""Unit tests for the body tracking signals (no TouchDesigner needed).

Run from the repository root:
  python -m unittest discover -s tests -v
"""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'TouchDesigner', 'project1', 'inputs'))

import pose_signals as ps  # noqa: E402


def standing(cx=0.5, wristL=None, wristR=None, visibility=1.0):
	"""A dancer facing the camera: torso 0.2 tall, hands hanging at the hips unless given."""
	points = [(cx, 0.5, visibility)] * ps.NUM_LANDMARKS
	points[ps.L_SHOULDER] = (cx + 0.05, 0.4, visibility)
	points[ps.R_SHOULDER] = (cx - 0.05, 0.4, visibility)
	points[ps.L_HIP] = (cx + 0.04, 0.6, visibility)
	points[ps.R_HIP] = (cx - 0.04, 0.6, visibility)
	points[ps.L_WRIST] = wristL or (cx + 0.1, 0.6, visibility)
	points[ps.R_WRIST] = wristR or (cx - 0.1, 0.6, visibility)
	return points


def withLegs(points, ankleY=0.92, kneeY=None, visibility=1.0, dx=0.0):
	"""points with knees and ankles; standing (torso 0.2, hips at 0.6): ankles 1.6 torsos below the hips."""
	points = list(points)
	cx = (points[ps.L_HIP][0] + points[ps.R_HIP][0]) / 2
	kneeY = kneeY if kneeY is not None else (points[ps.L_HIP][1] + ankleY) / 2
	for knee, ankle, side in ((ps.L_KNEE, ps.L_ANKLE, 1), (ps.R_KNEE, ps.R_ANKLE, -1)):
		points[knee] = (cx + side * 0.04 + dx, kneeY, visibility)
		points[ankle] = (cx + side * 0.04 + dx, ankleY, visibility)
	return points


def shifted(points, dy):
	"""The whole body moved up (dy < 0) or down in the picture."""
	return [(x, y + dy, v) for x, y, v in points]


def asJson(points):
	return json.dumps({'poseResults': {'landmarks': [[{'x': x, 'y': y, 'z': 0, 'visibility': v} for x, y, v in points]]}})


class ParsePose(unittest.TestCase):

	def test_reads_first_dancer(self):
		points = ps.parsePose(asJson(standing(cx=0.3)))
		self.assertEqual(len(points), 33)
		self.assertAlmostEqual(points[ps.L_HIP][0], 0.34)

	def test_nobody_or_bad_text(self):
		for text in ('', 'not json', '[]', '{}', '{"poseResults": {"landmarks": []}}',
				'{"poseResults": {"landmarks": [[{"x": 0}]]}}'):
			self.assertIsNone(ps.parsePose(text), text)

	def test_missing_visibility_counts_as_seen(self):
		text = json.dumps({'poseResults': {'landmarks': [[{'x': 0.5, 'y': 0.5, 'z': 0}] * 33]}})
		self.assertEqual(ps.parsePose(text)[0][2], 1.0)


class Measure(unittest.TestCase):

	def test_position_and_hands_down(self):
		v = ps.measure(standing(cx=0.25))
		self.assertAlmostEqual(v['pose_x'], 0.25)
		self.assertAlmostEqual(v['pose_hand_l'], 0.0)
		self.assertAlmostEqual(v['pose_hand_r'], 0.0)

	def test_hand_height_in_torso_lengths(self):
		# Torso 0.2: the left wrist one torso above the hips reads 0.5, two torsos 1.
		v = ps.measure(standing(wristL=(0.6, 0.4, 1.0), wristR=(0.4, 0.2, 1.0)))
		self.assertAlmostEqual(v['pose_hand_l'], 0.5)
		self.assertAlmostEqual(v['pose_hand_r'], 1.0)

	def test_spread(self):
		together = ps.measure(standing(wristL=(0.5, 0.5, 1.0), wristR=(0.5, 0.5, 1.0)))
		wide = ps.measure(standing(wristL=(0.8, 0.4, 1.0), wristR=(0.2, 0.4, 1.0)))
		self.assertAlmostEqual(together['pose_spread'], 0.0)
		self.assertAlmostEqual(wide['pose_spread'], 1.0)  # 0.6 apart > 2.8 torsos of 0.2

	def test_same_values_near_and_far(self):
		near = ps.measure(standing(wristL=(0.6, 0.4, 1.0)))
		far = [(0.5 + (x - 0.5) / 2, 0.5 + (y - 0.5) / 2, v) for x, y, v in standing(wristL=(0.6, 0.4, 1.0))]
		self.assertAlmostEqual(ps.measure(far)['pose_hand_l'], near['pose_hand_l'])

	def test_hips_out_of_picture(self):
		# A close webcam: shoulders 0.1 apart, hips not seen -> torso 0.13, hips 0.13 below the shoulders.
		points = standing(wristL=(0.6, 0.4, 1.0))
		points[ps.L_HIP] = (0.54, 1.2, 0.0)
		points[ps.R_HIP] = (0.46, 1.2, 0.0)
		v = ps.measure(points)
		self.assertAlmostEqual(v['pose_x'], 0.5)
		self.assertAlmostEqual(v['pose_hand_l'], 0.5)  # wrist at shoulder height: one torso above the estimated hips

	def test_unseen_dancer_and_unseen_hand(self):
		self.assertIsNone(ps.measure(None))
		self.assertIsNone(ps.measure(standing(visibility=0.1)))
		self.assertIsNone(ps.measure([(0.0, 0.0, 1.0)] * 33))  # the plugin's all-zero default
		v = ps.measure(standing(wristL=(0.6, 0.4, 0.1)))
		self.assertNotIn('pose_hand_l', v)
		self.assertNotIn('pose_spread', v)
		self.assertIn('pose_hand_r', v)


class SwapSides(unittest.TestCase):
	def test_mirrored_picture_gives_the_dancers_own_hands(self):
		# In a mirrored picture MediaPipe's left wrist is the dancer's right one.
		points = standing(wristL=(0.6, 0.4, 1.0), wristR=(0.4, 0.2, 1.0))
		v = ps.measure(ps.swapSides(points))
		self.assertAlmostEqual(v['pose_hand_l'], 1.0)
		self.assertAlmostEqual(v['pose_hand_r'], 0.5)

	def test_every_pair_swapped_once(self):
		points = [(float(i), 0.0, 1.0) for i in range(ps.NUM_LANDMARKS)]
		swapped = ps.swapSides(points)
		self.assertEqual(swapped[ps.L_WRIST], points[ps.R_WRIST])
		self.assertEqual(swapped[0], points[0])  # the nose has no pair
		self.assertEqual(ps.swapSides(swapped), points)
		self.assertIsNone(ps.swapSides(None))


class Tracker(unittest.TestCase):

	def test_first_frame_is_not_smoothed(self):
		v = ps.PoseTracker().update(standing(cx=0.3), 0.0, smooth=1.0)
		self.assertEqual(v['pose_present'], 1.0)
		self.assertAlmostEqual(v['pose_x'], 0.3)
		self.assertEqual(v['pose_energy'], 0.0)

	def test_smoothing_moves_part_way(self):
		t = ps.PoseTracker()
		t.update(standing(cx=0.3), 0.0, smooth=0.1)
		v = t.update(standing(cx=0.7), 0.1, smooth=0.1)
		self.assertGreater(v['pose_x'], 0.3)
		self.assertLess(v['pose_x'], 0.7)
		again = t.update(standing(cx=0.7), 0.1, smooth=0.1)  # same time again (dt 0): no change, no error
		self.assertAlmostEqual(again['pose_x'], v['pose_x'])
		self.assertLess(v['pose_x'], 0.7)

	def test_energy_rises_with_movement_and_sensitivity(self):
		def energyFor(step, sensitivity):
			t = ps.PoseTracker()
			t.update(standing(), 0.0, smooth=0)
			return t.update(standing(wristL=(0.6, 0.6 - step, 1.0)), 1 / 30, smooth=0, sensitivity=sensitivity)['pose_energy']
		still = energyFor(0.0, 1.0)
		small = energyFor(0.01, 1.0)
		self.assertEqual(still, 0.0)
		self.assertGreater(small, 0.0)
		self.assertGreater(energyFor(0.01, 2.0), small)
		self.assertLessEqual(energyFor(0.5, 10.0), 1.0)

	def test_energy_is_steady_when_results_are_slower_than_frames(self):
		# 60 frames a second, a new result every 4th frame (15 a second, like
		# MediaPipe); the left wrist moves at a steady 1.5 torso lengths a second.
		t = ps.PoseTracker()
		readings = []
		for frame in range(240):
			result = frame // 4
			wrist = (0.6, 0.6 - 0.02 * result, 1.0)   # 0.02 a result = 0.3 a second
			v = t.update(standing(wristL=wrist), frame / 60, smooth=0.1)
			readings.append(v['pose_energy'])
		late = readings[120:]
		self.assertGreater(min(late), 0.0)
		# Average change from one frame to the next: measured per frame it was 0.03.
		change = sum(abs(a - b) for a, b in zip(late, late[1:])) / len(late)
		self.assertLess(change, 0.005)

	def test_standing_still_with_jitter_reads_zero(self):
		t = ps.PoseTracker()
		for frame in range(60):
			jitter = 0.002 * (frame % 2)   # 0.01 torso lengths: below ENERGY_JITTER
			v = t.update([(x + jitter, y, vis) for x, y, vis in standing()], frame / 15, smooth=0)
		self.assertEqual(v['pose_energy'], 0.0)

	def test_holds_through_a_short_dropout_then_clears(self):
		t = ps.PoseTracker()
		t.update(standing(cx=0.3), 0.0)
		held = t.update(None, 0.3, hold=0.5)
		self.assertEqual(held['pose_present'], 1.0)
		self.assertAlmostEqual(held['pose_x'], 0.3)
		gone = t.update(None, 0.7, hold=0.5)
		self.assertEqual(gone, dict.fromkeys(ps.SIGNALS, 0.0))

	def test_unseen_hand_keeps_its_last_value(self):
		t = ps.PoseTracker()
		t.update(standing(wristL=(0.6, 0.4, 1.0)), 0.0, smooth=0)
		v = t.update(standing(wristL=(0.6, 0.6, 0.1)), 0.1, smooth=0)
		self.assertAlmostEqual(v['pose_hand_l'], 0.5)

	def test_flip_x(self):
		v = ps.PoseTracker().update(standing(cx=0.2), 0.0, flipX=True)
		self.assertAlmostEqual(v['pose_x'], 0.8)


class Zones(unittest.TestCase):

	def test_equal_zones(self):
		self.assertEqual([ps.zoneOf(x, 3) for x in (0.0, 0.2, 0.34, 0.5, 0.7, 1.0)], [1, 1, 2, 2, 3, 3])
		self.assertEqual([ps.zoneOf(x, 2) for x in (0.1, 0.6)], [1, 2])
		self.assertEqual(ps.zoneOf(0.9, 9), 5)  # at most MAX_ZONES
		self.assertEqual(ps.zoneOf(0.9, 0), 1)

	def test_margin_stops_flicker_at_a_border(self):
		self.assertEqual(ps.zoneOf(0.36, 3, current=1, margin=0.05), 1)  # just over the border: stays
		self.assertEqual(ps.zoneOf(0.39, 3, current=1, margin=0.05), 2)  # past the margin: changes
		self.assertEqual(ps.zoneOf(0.30, 3, current=2, margin=0.05), 2)
		self.assertEqual(ps.zoneOf(0.36, 3, current=1, margin=0.0), 2)

	def test_tracker_zone_signals(self):
		t = ps.PoseTracker()
		v = t.update(standing(cx=0.8), 0.0, zones=4)
		self.assertEqual(v['pose_zone'], 4.0)
		self.assertEqual([v['pose_zone%d' % i] for i in range(1, 6)], [0, 0, 0, 1, 0])
		v = t.update(None, 1.0, hold=0.5)
		self.assertEqual(v['pose_zone'], 0.0)
		self.assertEqual(v['pose_zone4'], 0.0)

	def test_zone_follows_flip(self):
		v = ps.PoseTracker().update(standing(cx=0.1), 0.0, flipX=True, zones=3)
		self.assertEqual(v['pose_zone'], 3.0)


class NewSignals(unittest.TestCase):
	def test_hand_across_from_the_body(self):
		# Torso 0.2: an arm stretched out 1.4 torsos to the picture right reads 1; at the hips 0.5.
		v = ps.measure(standing(wristL=(0.5 + 0.28, 0.4, 1.0), wristR=(0.5, 0.6, 1.0)))
		self.assertAlmostEqual(v['pose_handx_l'], 1.0)
		self.assertAlmostEqual(v['pose_handx_r'], 0.5)

	def test_hand_across_follows_flip(self):
		v = ps.PoseTracker().update(standing(wristL=(0.5 + 0.14, 0.4, 1.0)), 0.0, flipX=True)
		self.assertAlmostEqual(v['pose_handx_l'], 0.25)

	def test_lean(self):
		self.assertAlmostEqual(ps.measure(standing())['pose_lean'], 0.5)
		# Shoulders 0.2 to the picture right of hips 0.2 below them: 45 degrees, reads 1.
		points = standing()
		points[ps.L_SHOULDER] = (0.75, 0.4, 1.0)
		points[ps.R_SHOULDER] = (0.65, 0.4, 1.0)
		self.assertAlmostEqual(ps.measure(points)['pose_lean'], 1.0)
		flipped = ps.PoseTracker().update(points, 0.0, flipX=True)
		self.assertAlmostEqual(flipped['pose_lean'], 0.0)

	def test_level_standing_and_crouched(self):
		self.assertAlmostEqual(ps.measure(withLegs(standing()))['pose_level'], 1.0)
		# Ankles 0.5 torsos below the hips: a deep crouch, 0.
		self.assertAlmostEqual(ps.measure(withLegs(standing(), ankleY=0.7))['pose_level'], 0.0)

	def test_level_from_the_knees_when_the_ankles_are_not_seen(self):
		points = withLegs(standing(), ankleY=0.92)
		for i in (ps.L_ANKLE, ps.R_ANKLE):
			points[i] = (points[i][0], points[i][1], 0.1)
		self.assertAlmostEqual(ps.measure(points)['pose_level'], 1.0)

	def test_no_level_without_legs(self):
		self.assertNotIn('pose_level', ps.measure(withLegs(standing(), visibility=0.1)))

	def test_size_near_and_far(self):
		# Torso 0.2 of the picture: a quarter of the way from far (0.1) to near (0.5).
		self.assertAlmostEqual(ps.measure(standing())['pose_size'], 0.25)
		far = [(0.5 + (x - 0.5) * 0.5, 0.5 + (y - 0.5) * 0.5, v) for x, y, v in standing()]
		self.assertAlmostEqual(ps.measure(far)['pose_size'], 0.0)
		near = [(0.5 + (x - 0.5) * 2.5, 0.5 + (y - 0.5) * 2.5, v) for x, y, v in standing()]
		self.assertAlmostEqual(ps.measure(near)['pose_size'], 1.0)

	def test_size_moves_in_the_test_pose(self):
		sizes = [ps.measure(ps.testPose(t * 0.5))['pose_size'] for t in range(60)]
		self.assertGreater(max(sizes) - min(sizes), 0.1)

	def run_frames(self, frames, sensitivity=1.0):
		"""pose_jump for each frame, one body tracking result each at 15 a second.

		Real results always differ a little (sensor noise), so each frame gets a tiny shift."""
		t = ps.PoseTracker()
		out = []
		for i, points in enumerate(frames):
			noisy = shifted(points, 0.0005 * (i % 2))
			out.append(t.update(noisy, i / 15, smooth=0, jumpSensitivity=sensitivity)['pose_jump'])
		return out

	@staticmethod
	def starts(jumps):
		return sum(1 for a, b in zip([0.0] + jumps, jumps) if b > a)

	def test_jump_fires_once_and_resets(self):
		body = withLegs(standing())
		# 15 results a second; the whole body rises 0.04 a result (3 torsos a second).
		frames = [body] * 5 + [shifted(body, -0.04 * k) for k in range(1, 4)] + [body] * 10
		jumps = self.run_frames(frames)
		self.assertEqual(jumps[5], 1.0)
		self.assertEqual(self.starts(jumps), 1)   # no second start while still rising
		self.assertEqual(jumps[-1], 0.0)          # held only JUMP_HOLD

	def test_standing_up_is_not_a_jump(self):
		# The hips rise fast but the feet stay on the floor.
		frames = [withLegs(shifted(standing(), 0.12 - 0.04 * k), ankleY=0.92) for k in range(4)] + [withLegs(standing())] * 3
		self.assertEqual(max(self.run_frames(frames)), 0.0)

	def test_slow_rise_is_not_a_jump_unless_sensitive(self):
		body = withLegs(standing())
		frames = [body] * 3 + [shifted(body, -0.02 * k) for k in range(1, 4)]   # 1.5 torsos a second
		self.assertEqual(max(self.run_frames(frames)), 0.0)
		self.assertEqual(max(self.run_frames(frames, sensitivity=2.0)), 1.0)

	def test_jump_from_the_hips_when_the_ankles_are_not_seen(self):
		body = standing()   # no legs seen
		frames = [body] * 3 + [shifted(body, -0.04 * k) for k in range(1, 3)]
		self.assertEqual(max(self.run_frames(frames)), 1.0)


class TestPose(unittest.TestCase):

	def test_made_up_dancer_covers_the_ranges(self):
		t = ps.PoseTracker()
		seen = {name: [] for name in ps.SIGNALS}
		for frame in range(30 * 20):
			v = t.update(ps.testPose(frame / 30), frame / 30, smooth=0)
			for name in ps.SIGNALS:
				seen[name].append(v[name])
		self.assertEqual(min(seen['pose_present']), 1.0)
		self.assertLess(min(seen['pose_x']), 0.3)
		self.assertGreater(max(seen['pose_x']), 0.7)
		self.assertGreater(max(seen['pose_spread']) - min(seen['pose_spread']), 0.3)
		for name in ('pose_hand_l', 'pose_hand_r'):
			self.assertLess(min(seen[name]), 0.2, name)
			self.assertGreater(max(seen[name]), 0.8, name)
		self.assertGreater(max(seen['pose_energy']), 0.1)
		self.assertEqual(min(seen['pose_level']), 1.0)
		self.assertLess(min(seen['pose_lean']), 0.4)
		self.assertGreater(max(seen['pose_lean']), 0.6)
		self.assertGreater(max(seen['pose_handx_l']) - min(seen['pose_handx_l']), 0.3)
		jumps = sum(1 for a, b in zip(seen['pose_jump'], seen['pose_jump'][1:]) if b > a)
		self.assertEqual(jumps, int(20 / ps.TEST_JUMP_EVERY) + 1)   # one start per test jump


if __name__ == '__main__':
	unittest.main()
