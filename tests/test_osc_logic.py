"""Unit tests for the OSC sender logic (no TouchDesigner needed).

Run from the repository root:
  python -m unittest discover -s tests -v
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'TouchDesigner', 'project1', 'osc_out'))

import osc_logic as ol  # noqa: E402


def addresses(messages):
	return [a for a, _ in messages]


class Scale(unittest.TestCase):

	def test_range_and_clamp(self):
		self.assertEqual(ol.scale(-90, -90, 90), 0.0)
		self.assertEqual(ol.scale(0, -90, 90), 0.5)
		self.assertEqual(ol.scale(200, -90, 90), 1.0)
		self.assertEqual(ol.scale(-200, -90, 90), 0.0)


class Continuous(unittest.TestCase):

	def test_only_present_signals(self):
		msgs = dict(ol.continuousMessages({'serial_w2_pitch': 45.0, 'pose_x': 0.25}))
		self.assertEqual(msgs, {'/wearable/2/pitch': [0.75], '/pose/x': [0.25]})

	def test_quiet_sources_send_nothing(self):
		self.assertEqual(ol.continuousMessages({'serial_w1_live': 0, 'serial_w1_pitch': 10.0}), [])
		self.assertEqual(ol.continuousMessages({'pose_present': 0, 'pose_x': 0.4}), [])
		self.assertEqual(len(ol.continuousMessages({'serial_w1_live': 1, 'serial_w1_pitch': 10.0})), 1)

	def test_channel_names_cover_inputs(self):
		names = ol.channelNames()
		self.assertIn('serial_w3_hitdir', names)
		self.assertIn('pose_zone', names)
		self.assertIn('camera_right', names)

	def test_camera(self):
		msgs = dict(ol.continuousMessages({'camera_motion': 0.3}))
		self.assertEqual(msgs, {'/camera/motion': [0.3]})


class Changes(unittest.TestCase):

	def test_hit_sent_once_with_direction(self):
		prev = {}
		sig = {'serial_w1_hit': 1, 'serial_w1_hitdir': 3}
		self.assertIn(('/wearable/1/hit', [1, 3]), ol.changeMessages(sig, prev))
		# Held flag on the next frame: no second hit.
		self.assertNotIn('/wearable/1/hit', addresses(ol.changeMessages(sig, sig)))
		# Flag falls, then rises again: a new hit.
		low = {'serial_w1_hit': 0, 'serial_w1_hitdir': 3}
		self.assertIn('/wearable/1/hit', addresses(ol.changeMessages(sig, low)))

	def test_button(self):
		self.assertIn(('/wearable/3/btn', [1]), ol.changeMessages({'serial_w3_btn': 1}, {'serial_w3_btn': 0}))

	def test_states_on_change_and_first_seen(self):
		self.assertIn(('/wearable/1/still', [1]), ol.changeMessages({'serial_w1_still': 1}, {}))
		self.assertEqual(ol.changeMessages({'serial_w1_still': 1}, {'serial_w1_still': 1}), [])
		self.assertIn(('/pose/zone', [4]), ol.changeMessages({'pose_zone': 4}, {'pose_zone': 3}))


class SenderStep(unittest.TestCase):

	def test_ping_version_once_a_second(self):
		s = ol.Sender()
		first = addresses(s.step(0.0, {}, {}))
		self.assertIn('/inputs/ping', first)
		self.assertIn('/inputs/version', first)
		self.assertNotIn('/inputs/ping', addresses(s.step(0.5, {}, {})))
		self.assertIn('/inputs/ping', addresses(s.step(1.0, {}, {})))

	def test_states_resent_with_ping(self):
		s = ol.Sender()
		sig = {'serial_w1_still': 1, 'serial_w1_hit': 1, 'pose_zone': 2}
		s.step(0.0, sig, {'play': 1, 'phase': 3})
		quiet = addresses(s.step(0.5, sig, {'play': 1, 'phase': 3}))
		self.assertNotIn('/wearable/1/still', quiet)
		again = s.step(1.0, sig, {'play': 1, 'phase': 3})
		self.assertIn(('/wearable/1/still', [1]), again)
		self.assertIn(('/pose/zone', [2]), again)
		self.assertIn(('/clock/play', [1]), again)
		self.assertIn(('/show/phase', [3]), again)
		self.assertNotIn('/wearable/1/hit', addresses(again))   # events are never resent
		self.assertEqual(addresses(again).count('/wearable/1/still'), 1)

	def test_rate_limits_continuous(self):
		s = ol.Sender()
		sig = {'pose_x': 0.5}
		self.assertIn('/pose/x', addresses(s.step(0.0, sig, {}, rate=10)))
		self.assertNotIn('/pose/x', addresses(s.step(0.05, sig, {}, rate=10)))
		self.assertIn('/pose/x', addresses(s.step(0.1, sig, {}, rate=10)))

	def test_clock_play_phase_notes(self):
		s = ol.Sender()
		msgs = s.step(0.0, {}, {'play': 1, 'time': 0.0, 'phase': 2, 'notes': [60]})
		self.assertIn(('/clock/play', [1]), msgs)
		self.assertIn(('/show/phase', [2]), msgs)
		self.assertIn(('/midi/note', [60]), msgs)
		again = addresses(s.step(0.1, {}, {'play': 1, 'time': 0.1, 'phase': 2}))
		self.assertNotIn('/clock/play', again)
		self.assertNotIn('/show/phase', again)

	def test_beats_only_with_bpm_and_play(self):
		self.assertEqual(ol.beatOf(0.0, 120), 1)
		self.assertEqual(ol.beatOf(0.5, 120), 2)
		self.assertEqual(ol.beatOf(1.0, 0), 0)
		s = ol.Sender()
		self.assertIn(('/clock/beat', [1]), s.step(0.0, {}, {'play': 1, 'time': 0.0, 'bpm': 120}))
		self.assertNotIn('/clock/beat', addresses(s.step(0.1, {}, {'play': 1, 'time': 0.1, 'bpm': 120})))
		self.assertIn(('/clock/beat', [2]), s.step(0.6, {}, {'play': 1, 'time': 0.6, 'bpm': 120}))

	def test_test_signals_cover_every_address(self):
		s = ol.Sender()
		seen = set()
		for i in range(600):          # 10 s at 60 fps
			seen.update(addresses(s.step(i / 60.0, ol.testSignals(i / 60.0), {})))
		for n in ol.WEARABLES:
			for name in list(ol.WEARABLE_CONTINUOUS) + list(ol.WEARABLE_STATES) + list(ol.WEARABLE_EVENTS):
				self.assertIn('/wearable/%d/%s' % (n, name), seen)
		for name in list(ol.POSE_CONTINUOUS) + list(ol.POSE_STATES):
			self.assertIn('/pose/' + name, seen)
		for name in ol.CAMERA_CONTINUOUS:
			self.assertIn('/camera/' + name, seen)


class ReceiverOff(unittest.TestCase):

	def test_live_zero_reaches_the_rig_and_values_stop(self):
		sender = ol.Sender()
		on = {'serial_w1_live': 1.0, 'serial_w1_still': 0.0, 'serial_w1_pitch': 10.0, 'camera_motion': 0.2}
		clock = {'play': 0, 'time': 0.0, 'bpm': 0, 'phase': 1, 'notes': []}
		sender.step(0.0, on, clock)
		off = ol.receiverOff(on)
		self.assertNotIn('serial_w1_pitch', off)
		sent = sender.step(0.1, off, clock)
		self.assertIn(('/wearable/1/live', [0]), sent)
		self.assertFalse([a for a, _ in sent if a == '/wearable/1/pitch'])
		self.assertIn(('/camera/motion', [0.2]), sent)

	def test_live_zero_repeats_with_the_ping(self):
		sender = ol.Sender()
		clock = {'play': 0, 'time': 0.0, 'bpm': 0, 'phase': 1, 'notes': []}
		off = ol.receiverOff({})
		sender.step(0.0, off, clock)
		sent = sender.step(1.5, off, clock)
		self.assertIn(('/wearable/3/live', [0]), sent)

class Log(unittest.TestCase):

	def test_values_grouped_and_events(self):
		log = ol.MessageLog()
		log.record([('/wearable/1/pitch', [0.5]), ('/wearable/1/hit', [1, 3]), ('/wearable/1/still', [1])], '10:00:01')
		log.record([('/wearable/1/still', [1]), ('/midi/note', [60])], '10:00:02')
		lines = log.lines()
		self.assertEqual(lines[:2], ['/wearable/1  hit 1 3  pitch .50  still 1', '/midi  note 60'])
		events = lines[lines.index('EVENTS') + 1:]
		self.assertEqual(events, ['10:00:02  /midi/note 60', '10:00:01  /wearable/1/still 1', '10:00:01  /wearable/1/hit 1 3'])

	def test_phase_logged_only_when_it_changes(self):
		log = ol.MessageLog()
		log.record([('/show/phase', [2])], 'a')
		log.record([('/show/phase', [2])], 'b')
		log.record([('/show/phase', [3])], 'c')
		events = log.lines()[log.lines().index('EVENTS') + 1:]
		self.assertEqual(events, ['c  /show/phase 3', 'a  /show/phase 2'])

	def test_ping_is_not_an_event(self):
		log = ol.MessageLog()
		log.record([('/inputs/ping', [1]), ('/clock/time', [3.0])], 't')
		self.assertEqual(log.lines()[-1], 'EVENTS')


class PoseV03(unittest.TestCase):
	def test_new_continuous_addresses(self):
		msgs = dict(ol.continuousMessages({'pose_level': 0.25, 'pose_lean': 0.5, 'pose_handx_l': 0.1, 'pose_handx_r': 0.9}))
		self.assertEqual(msgs, {'/pose/level': [0.25], '/pose/lean': [0.5], '/pose/handx_l': [0.1], '/pose/handx_r': [0.9]})

	def test_jump_is_an_event_sent_once(self):
		self.assertEqual(ol.changeMessages({'pose_jump': 1}, {'pose_jump': 0}), [('/pose/jump', [1])])
		self.assertEqual(ol.changeMessages({'pose_jump': 1}, {'pose_jump': 1}), [])
		self.assertNotIn('/pose/jump', [a for a, _ in ol.stateMessages({'pose_jump': 1})])

	def test_size_address(self):
		self.assertEqual(dict(ol.continuousMessages({'pose_size': 0.3})), {'/pose/size': [0.3]})

	def test_sender_reads_the_new_channels(self):
		for name in ('pose_level', 'pose_lean', 'pose_handx_l', 'pose_handx_r', 'pose_jump', 'pose_size'):
			self.assertIn(name, ol.channelNames())

	def test_test_signals_jump(self):
		sender = ol.Sender()
		sent = []
		for i in range(60 * 9):
			sent += [a for a, _ in sender.step(i / 60, ol.testSignals(i / 60), {})]
		self.assertEqual(sent.count('/pose/jump'), 3)   # every 4 s: at 0, 4 and 8 s


if __name__ == '__main__':
	unittest.main()
