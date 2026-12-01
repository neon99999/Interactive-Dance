"""Phases: the piece in up to 10 phases, following the song.

Pure Python with no TouchDesigner imports, so it is unit-tested in plain
Python (tests/test_phases.py). PhasesExt (the phases component) is the
TouchDesigner side.

A phase is one part of the song. The phase number is sent to the projection
rig as /show/phase (osc_out); the rig keeps the look of each phase. A phase
starts from a MIDI note of the song (Note for This Phase, Follow MIDI on),
from the Phase menu, or from the number keys: 1-9 select phases 1-9 and 0
selects phase 10.
"""

NUM_PHASES = 10


def phaseSwitches(note_ons, phase_notes):
	"""[(time, phase)] in time order: the song's notes that start a phase. phase_notes: {phase: note}."""
	by_note = {}
	for phase, note in phase_notes.items():
		if 0 <= note <= 127:
			by_note.setdefault(int(note), phase)
	return sorted((t, by_note[note]) for t, note in note_ons if note in by_note)


def phaseAt(switches, t):
	"""The phase at time t: the last switch at or before t, or None before the first one."""
	current = None
	for te, phase in switches:
		if te > t:
			break
		current = phase
	return current


def notesBetween(note_ons, t0, t1):
	"""Notes that start in (t0, t1]: what the song played since the last frame."""
	return [note for t, note in note_ons if t0 < t <= t1]


def keyPhase(key):
	"""The phase a number key selects ('1' -> 1 ... '9' -> 9, '0' -> 10), or None for any other key."""
	key = str(key).strip()
	if len(key) != 1 or not key.isdigit():
		return None
	phase = int(key) or 10
	return phase if phase <= NUM_PHASES else None
