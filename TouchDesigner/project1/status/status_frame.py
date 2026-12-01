"""status_frame: a few times a second, write the status lines into status_lines.

The status page is the main hub. Left: the settings of one part (Section
menu: webcam, body tracking, wearables, OSC, video, music, phases ...) and,
below them, the status text (whether every input works and what goes to the
projection rig). Right, large: one view (Main menu: camera and body, camera
picture, wearables, MIDI notes, OSC messages). text_status draws
status_lines; pars_section shows the chosen section's parameters; view_main
shows mainView(Main).
Labels go through lang (English / Spanish).
"""

EVERY_FRAMES = 15
WEARABLES = (1, 2, 3)

# Section menu (Status page) -> (component, parameter page) shown by pars_section.
SECTIONS = {
	'webcam': ('inputs', 'Webcam'), 'body': ('inputs', 'Pose'), 'wearables': ('inputs', 'Serial'),
	'rig': ('osc_out', 'OSC'), 'video': ('video_out', 'Spout'), 'music': ('transport', 'Transport'),
	'phases': ('phases', 'Phases'), 'test': ('inputs', 'Simulated'), 'oscin': ('inputs', 'OSC'),
	'monitor': ('wearable_monitor', 'Wearables'), 'language': ('lang', 'Language')}
SECTION_LABELS = {
	'webcam': 'Webcam', 'body': 'Body Tracking', 'wearables': 'Wearables (Serial)', 'rig': 'OSC to the Rig',
	'video': 'Video to the Rig (Spout)', 'music': 'Music and MIDI', 'phases': 'Phases', 'test': 'Test Inputs',
	'oscin': 'OSC In', 'monitor': 'Wearable Monitor', 'language': 'Language / Idioma'}

# Main menu (Status page) -> the TOP shown large by view_main (relative to status).
MAIN_VIEWS = {
	'camera': '../pose_monitor/null_out', 'picture': '../video_out/sel_camera',
	'wearables': '../wearable_monitor/null_out', 'midi': '../midi_monitor/null_out', 'osc': 'text_osc'}
MAIN_LABELS = {
	'camera': 'Camera and Body', 'picture': 'Camera Picture (to the Rig)', 'wearables': 'Wearables',
	'midi': 'MIDI Notes', 'osc': 'OSC Messages'}


def mainView(name):
	"""The TOP path for a Main menu value; unknown -> camera."""
	return MAIN_VIEWS.get(str(name), MAIN_VIEWS['camera'])


def section(name):
	"""(component, page) for a Section menu value; unknown -> webcam."""
	return SECTIONS.get(str(name), SECTIONS['webcam'])


def onStart():
	"""Project start: open the status window (full screen) when Open on Start is on."""
	if parent.Status.par.Openonstart.eval():
		run("op.Status.op('window').par.winopen.pulse()", delayFrames=30)   # after the project has loaded


def onFrameStart(frame):
	if frame % EVERY_FRAMES:
		return
	lines = _lines()
	table = op('status_lines')
	text = '\n'.join(lines)
	if table.text != text:
		table.text = text


def _t(key, default):
	lang = getattr(op, 'Lang', None)
	return lang.T(key, default) if lang is not None else default


def _chan(chop, name, default=0.0):
	ch = chop[name] if chop is not None else None
	return float(ch.eval()) if ch is not None else default


def _lines():
	inputs = op.Inputs
	signals = inputs.op('signals')
	lines = [_t('status.inputs', 'INPUTS'),
		'  %s: %s' % (_t('status.webcam', 'Webcam'), inputs.par.Webcamstatus.eval()),
		'  %s: %s' % (_t('status.wearables', 'Wearables'), inputs.par.Serialstatus.eval())]
	live = []
	reading = str(inputs.par.Serialstatus.eval()).startswith('Reading')
	for n in WEARABLES if reading else ():
		if signals is not None and signals['serial_w%d_live' % n] is not None:
			on = _chan(signals, 'serial_w%d_live' % n) > 0.5
			live.append('%d %s' % (n, _t('status.on', 'on') if on else _t('status.quiet', 'quiet')))
	if live:
		lines.append('    ' + ',  '.join(live))
	if _chan(signals, 'pose_present') > 0.5:
		body = '%s %d' % (_t('status.seen_zone', 'dancer seen, zone'), int(_chan(signals, 'pose_zone')))
	else:
		body = _t('status.not_seen', 'nobody seen')
	lines.append('  %s: %s' % (_t('status.body', 'Body tracking'), body))
	lines.append('')
	lines.append(_t('status.to_rig', 'TO THE RIG'))
	osc = getattr(op, 'OscOut', None)
	lines.append('  OSC: %s' % (osc.par.Status.eval() if osc is not None else '-'))
	video = op('../video_out')
	if video is None or not video.par.Active.eval():
		vtext = _t('status.off', 'off')
	else:
		err = video.op('spout_camera').errors()
		vtext = (_t('status.error', 'error') + ': ' + err.strip().split('Error:')[-1].strip()[:70]) if err else 'Spout camera, body_mask'
	lines.append('  %s: %s' % (_t('status.video', 'Video'), vtext))
	lines.append('')
	transport = op.Transport
	playing = transport.par.Play.eval()
	lines.append('%s: %s  %.1f s     %s: %s' % (
		_t('status.music', 'Music'), _t('status.playing', 'playing') if playing else _t('status.paused', 'paused'),
		float(transport.time.seconds), _t('status.phase', 'Phase'), op.Phases.par.Phase.eval()))
	return lines
