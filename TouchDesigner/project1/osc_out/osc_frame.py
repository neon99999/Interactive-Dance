"""Each frame: inputs -> osc_logic.Sender -> oscout_rig (OSC to the projection rig).

Runs at frame end, after transport's note_events has filled notes_now this frame.
Settings are on the osc_out COMP's OSC page. Address list v0.2:
global-knowledge/coms/dance-workshop--projection-mapping-rig/osc-addresses.md
"""

_sender = None
_status = {'next': 0.0, 'count': 0}


def onFrameEnd(frame):
	global _sender
	comp = parent.OscOut
	logic = op('osc_logic').module
	if _sender is None or not isinstance(_sender, logic.Sender):
		_sender = logic.Sender()   # new after a reload of osc_logic
	if not comp.par.Active.eval():
		_sender.reset()
		_setStatus(comp, 'Off')
		return
	now = absTime.seconds
	if comp.par.Test.eval():
		signals = logic.testSignals(now)
	else:
		sel = op('sel_signals')
		names = ' '.join(logic.channelNames())
		if sel.par.channames.eval() != names:
			sel.par.channames = names   # keep the select in step with osc_logic
		signals = {c.name: c.eval() for c in sel.chans()}
		if not str(op.Inputs.par.Serialstatus.eval()).startswith('Reading'):
			# Receiver not open: the wearable channels hold their last, stale values.
			signals = {k: v for k, v in signals.items() if not k.startswith('serial_')}
	clock = {'play': op.Transport.par.Play.eval(), 'time': op.Transport.time.seconds,
		'bpm': comp.par.Bpm.eval(), 'phase': _int(op.Phases.par.Phase.eval()),
		'notes': _notes(op.Transport.op('notes_now'))}
	out = op('oscout_rig')
	for address, args in _sender.step(now, signals, clock, comp.par.Rate.eval()):
		out.sendOSC(address, args)
		_status['count'] += 1
	if now >= _status['next']:
		_status['next'] = now + 1.0
		_setStatus(comp, '%s%d messages/s to %s:%d' % ('TEST: ' if comp.par.Test.eval() else '',
			_status['count'], comp.par.Address.eval(), comp.par.Port.eval()))
		_status['count'] = 0


def _notes(table):
	if table is None:
		return []
	return [_int(table[r, 0].val) for r in range(1, table.numRows)]


def _int(text):
	try:
		return int(float(text))
	except (TypeError, ValueError):
		return 0


def _setStatus(comp, text):
	if comp.par.Status.eval() != text:
		comp.par.Status = text
