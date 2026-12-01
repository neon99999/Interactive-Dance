"""phases_changed: route the phases page's parameter changes to PhasesExt."""


def onValueChange(par, prev):
	ext = parent.Phases.ext.Phases
	if par.name == 'Phase':
		ext.onPhaseChange()
	elif par.name == 'Phasenote':
		ext.onPhaseNoteChange()


def onPulse(par):
	return
