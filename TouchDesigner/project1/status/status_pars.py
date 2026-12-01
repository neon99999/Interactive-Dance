"""status_pars: Open Status Window opens the status page in its window."""


def onPulse(par):
	if par.name == 'Openwindow':
		op('window').par.winopen.pulse()
