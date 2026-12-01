"""Unit tests for the MIDI file note helpers (no TouchDesigner needed).

Run from the repository root:
  python -m unittest discover -s tests -v
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'TouchDesigner', 'project1', 'transport'))

import midi_notes as mn  # noqa: E402


class NoteStarts(unittest.TestCase):

	def test_rises_in_time_order(self):
		notes = mn.noteStarts(['n60', 'n62'], [[0, 1, 1, 0, 1], [1, 0, 0, 0, 0]], 2)
		self.assertEqual(notes, [(0.0, 62), (0.5, 60), (2.0, 60)])

	def test_bad_channel_name_skipped(self):
		self.assertEqual(mn.noteStarts(['nx'], [[1]], 1), [])


class Names(unittest.TestCase):

	def test_note_name(self):
		self.assertEqual(mn.noteName(60), 'C4')
		self.assertEqual(mn.noteName(61), 'C#4')
		self.assertEqual(mn.noteName(21), 'A0')


class Recent(unittest.TestCase):

	def test_recent_oldest_first(self):
		notes = [(1.0, 60), (1.5, 64), (3.0, 67)]
		self.assertEqual(mn.recentNotes(notes, 2.0, 1.5), [(60, 1.0), (64, 0.5)])
		self.assertEqual(mn.recentNotes(notes, 0.5, 1.0), [])


if __name__ == '__main__':
	unittest.main()
