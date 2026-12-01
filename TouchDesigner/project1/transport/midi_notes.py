"""MIDI file notes: every Note On of the loaded MIDI file, with its time.

Read by phases (Follow MIDI: a phase note switches the phase) and by
midi_monitor. noteOns() is the TouchDesigner side and caches its result until
the MIDI file changes; the other functions are pure Python, unit-tested in
tests/test_midi_notes.py.
"""

NOTE_NAMES = ('C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B')

_cache = {'key': None, 'notes': []}


def noteStarts(names, gates, rate):
	"""[(seconds, note)] for every rise of each gate channel.

	names: channel names like 'n60'; gates: one list of 0/1 (or bool) per channel;
	rate: samples per second. A gate already on at sample 0 counts as a start.
	"""
	notes = []
	for name, row in zip(names, gates):
		try:
			note = int(str(name)[1:])
		except ValueError:
			continue
		row = list(row)
		starts = [0] if row and row[0] else []
		starts += [i for i in range(1, len(row)) if row[i] and not row[i - 1]]
		notes += [(i / float(rate), note) for i in starts]
	return sorted(notes)


def noteName(note):
	"""60 -> 'C4' (the common convention; some DAWs, e.g. Ableton, call 60 'C3')."""
	return '%s%d' % (NOTE_NAMES[note % 12], note // 12 - 1)


def recentNotes(note_ons, t, hold):
	"""Notes that started within the last hold seconds before t: [(note, age)], oldest first.

	Depends only on the playback position, so seeking shows exactly what is due there.
	"""
	recent = [(t - start, note) for start, note in note_ons if 0.0 <= t - start < hold]
	recent.sort(key=lambda item: (-item[0], item[1]))
	return [(note, age) for age, note in recent]


def noteOns():
	"""((seconds, note) for every Note On in the MIDI file, cache key). TouchDesigner only."""
	transport = getattr(op, 'Transport', None)
	clip = transport.op('midiin_notes') if transport else None
	if clip is None or clip.numChans == 0:
		return [], None
	key = (str(transport.par.Midifile.eval()), clip.numSamples, clip.numChans)
	if key != _cache['key']:
		gates = clip.numpyArray() > 0
		_cache['notes'] = noteStarts([c.name for c in clip.chans()], gates.tolist(), clip.rate)
		_cache['key'] = key
	return _cache['notes'], key
