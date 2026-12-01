"""status_pars: Open Status Window opens the window; Main = OSC Messages turns on Show Messages.

osc_out keeps the message log only while Show Messages is on (it costs a
little), so it follows the Main view.
"""


def onPulse(par):
	if par.name == 'Openwindow':
		op('window').par.winopen.pulse()


def onValueChange(par, prev):
	if par.name == 'Main':
		osc = getattr(op, 'OscOut', None)
		if osc is not None:
			osc.par.Showmessages = 1 if par.eval() == 'osc' else 0
