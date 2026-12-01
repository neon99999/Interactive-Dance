"""phases_frame: once per frame, follow the song's phase notes (PhasesExt.frame)."""


def onFrameStart(frame):
	parent.Phases.ext.Phases.frame()
