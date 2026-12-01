"""Phases page: the piece in up to 10 phases, following the song.

The phase number is sent to the projection rig as /show/phase (osc_out); the
rig keeps the look of each phase (its presets). This component only decides
which phase it is.

The phase changes from the Phase menu, the number keys (1-9 = phases 1-9,
0 = phase 10, see phase_keys) or the song: with Follow MIDI on, the last
phase note (Note for This Phase) the song played selects the phase.

phase_logic holds the rules (unit-tested in plain Python); this extension
is the TouchDesigner side.
"""

from typing import Optional


class PhasesExt:
	"""Phase parameters and following the song's phase notes."""

	def __init__(self, ownerComp: COMP) -> None:
		self.ownerComp = ownerComp
		self._lastMidiPhase = None

	def onDestroyTD(self) -> None:
		pass

	def onInitTD(self) -> None:
		run('args[0].postInit()', self, delayFrames=5)

	def postInit(self) -> None:
		"""Show the current phase's note (idempotent)."""
		self.onPhaseChange()

	# ------------------------------------------------------------ public

	def SelectPhase(self, phase: int) -> None:
		"""Switch to phase 1-10 now (number keys, scripts)."""
		if 1 <= phase <= self._logic().NUM_PHASES and phase != self._phase():
			self.ownerComp.par.Phase = str(phase)

	# ------------------------------------------------------------ wiring (called by the COMP's own DATs)

	def onPhaseChange(self) -> None:
		"""Phase changed: show its note in Note for This Phase."""
		comp = self.ownerComp
		note = comp.par['Phasenote%d' % self._phase()]
		if note is not None and int(comp.par.Phasenote.eval()) != int(note.eval()):
			comp.par.Phasenote.val = int(note.eval())

	def onPhaseNoteChange(self) -> None:
		"""Note for This Phase changed: keep it as the shown phase's note."""
		comp = self.ownerComp
		stored = comp.par['Phasenote%d' % self._phase()]
		if stored is not None and int(stored.eval()) != int(comp.par.Phasenote.eval()):
			stored.val = int(comp.par.Phasenote.eval())

	def onKey(self, key: str) -> None:
		"""A number key was pressed: 1-9 select phases 1-9, 0 selects phase 10."""
		phase = self._logic().keyPhase(key)
		if phase is not None:
			self.SelectPhase(phase)

	def frame(self) -> None:
		"""Once per frame: with Follow MIDI on, the song's last phase note selects the phase."""
		comp = self.ownerComp
		if not comp.par.Followmidi.eval():
			return
		logic = self._logic()
		transport = getattr(op, 'Transport', None)
		if transport is None:
			return
		note_ons = transport.op('midi_notes').module.noteOns()[0]
		notes = {p: int(comp.par['Phasenote%d' % p].eval()) for p in range(1, logic.NUM_PHASES + 1)}
		switches = logic.phaseSwitches(note_ons, notes)
		# Before the first phase note the piece is in phase 1.
		midi_phase = logic.phaseAt(switches, float(transport.time.seconds)) or (1 if switches else None)
		if midi_phase is not None and midi_phase != self._lastMidiPhase and midi_phase != self._phase():
			comp.par.Phase = str(midi_phase)
		self._lastMidiPhase = midi_phase

	# ------------------------------------------------------------ private

	def _logic(self):
		return self.ownerComp.op('phase_logic').module

	def _phase(self) -> int:
		try:
			return int(self.ownerComp.par.Phase.eval())
		except ValueError:
			return 1
