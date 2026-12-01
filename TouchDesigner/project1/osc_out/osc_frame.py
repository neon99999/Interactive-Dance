"""Each frame: inputs -> osc_logic.Sender -> oscout_rig (OSC to the projection rig).

Runs at frame end, after transport's note_events has filled notes_now this frame.
Settings are on the osc_out COMP's OSC page. Address list v0.2:
global-knowledge/coms/dance-workshop--projection-mapping-rig/osc-addresses.md
"""

import time

_sender = None
_log = None
_status = {'next': 0.0, 'count': 0, 'nextlog': 0.0}
LOG_EVERY_S = 0.25


def onFrameEnd(frame):
	global _sender, _log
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
	messages = _sender.step(now, signals, clock, comp.par.Rate.eval())
	for address, args in messages:
		out.sendOSC(address, args)
		_status['count'] += 1
	_updateLog(comp, logic, messages, now)
	if now >= _status['next']:
		_status['next'] = now + 1.0
		_setStatus(comp, '%s%d messages/s to %s:%d' % ('TEST: ' if comp.par.Test.eval() else '',
			_status['count'], comp.par.Address.eval(), comp.par.Port.eval()))
		_status['count'] = 0


def _updateLog(comp, logic, messages, now):
	"""Show Messages on: keep what was sent and write it to message_log a few times a second."""
	global _log
	if not comp.par.Showmessages.eval():
		_log = None
		return
	if _log is None or not isinstance(_log, logic.MessageLog):
		_log = logic.MessageLog()
	_log.record(messages, time.strftime('%H:%M:%S'))
	if now >= _status['nextlog']:
		_status['nextlog'] = now + LOG_EVERY_S
		text = '\n'.join(_log.lines())
		table = op('message_log')
		if table.text != text:
			table.text = text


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
