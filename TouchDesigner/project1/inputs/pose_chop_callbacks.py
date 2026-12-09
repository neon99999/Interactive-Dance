"""pose_chop: the pose_* body tracking signals, one sample each.

The landmarks come from the MediaPipe plugin (mediapipe/MediaPipe, its pose
output) or, for Test Dancer, from pose_signals.testPose. pose_signals does
the measuring and smoothing; the Pose page holds the settings.

The latest landmarks are kept in LastPoints for pose_points (the skeleton
drawn on pose_monitor).
"""

# Runtime state: kept between cooks, reset when this text changes or the
# project reopens (deliberately not op.storage, which TDXN would save).
_tracker = None
LastPoints = None
# MediaPipe's pose DAT keeps its last result when MediaPipe stalls, so a frozen
# browser looked like a dancer standing still. A body result unchanged for
# longer than STALE_SECONDS counts as no dancer; ResultAge is shown in the
# Webcam Status. (A stall while nobody is in view reads as 'no dancer seen'.)
STALE_SECONDS = 1.0
_lastText = None
_lastResultAt = None
ResultAge = 0.0
_parsed = [None, None, None]   # [text, mirrored, points] of the last parsed result


def onSetupParameters(scriptOp):
	"""Frame (Cook page, expression absTime.frame): reading it makes this CHOP cook every frame."""
	page = next((pg for pg in scriptOp.customPages if pg.name == 'Cook'), None) or scriptOp.appendCustomPage('Cook')
	if scriptOp.par['Frame'] is None:
		par = page.appendInt('Frame', label='Frame')[0]
		par.expr = 'absTime.frame'
		par.readOnly = True
		par.help = 'absTime.frame. onCook reads it while Source is Webcam or Test, so the CHOP cooks every frame.'


def onPulse(par):
	return


def onCook(scriptOp):
	global _tracker, LastPoints, _lastText, _lastResultAt, ResultAge
	signals = op('pose_signals').module
	settings = parent.Inputs.par
	source = settings.Posesource.eval()
	now = absTime.seconds
	if _tracker is None:
		_tracker = signals.PoseTracker()
	_matchMediapipeCooking(source == 'camera')
	if source in ('camera', 'test') and scriptOp.par['Frame'] is not None:
		# Cook every frame. Without this the CHOP cooked only when MediaPipe's pose
		# DAT changed, so a frozen result (MediaPipe with no picture, or a result
		# loaded with the project) was never found stale and stayed 'dancer seen'.
		scriptOp.par.Frame.eval()
	if source == 'camera':
		results = op('mediapipe/MediaPipe/pose')
		text = results.text if results is not None else None
		plugin = op('mediapipe/MediaPipe')
		# The plugin mirrors the webcam (Flip on), so MediaPipe's left is the
		# dancer's right: swap them back, so hand_l is the dancer's own left hand.
		mirrored = bool(plugin.par.Wflip.eval()) if plugin is not None and plugin.par['Wflip'] is not None else False
		if text is None:
			points = None
		elif text == _parsed[0] and mirrored == _parsed[1]:
			points = _parsed[2]   # now cooked every frame: parse only a new result
		else:
			points = signals.parsePose(text)
			if mirrored:
				points = signals.swapSides(points)
			_parsed[:] = [text, mirrored, points]
		if text != _lastText or _lastResultAt is None or not points:
			# A new result, or an empty one: MediaPipe repeats the same empty
			# text while nobody is in view, which is not a stall.
			_lastText, _lastResultAt = text, now
		ResultAge = now - _lastResultAt
		if ResultAge > STALE_SECONDS:
			points = None
	elif source == 'test':
		points = signals.testPose(now)
	else:
		_tracker.reset()
		points = None
	LastPoints = points
	values = _tracker.update(points, now, smooth=settings.Posesmooth.eval(),
		sensitivity=settings.Posesensitivity.eval(), hold=settings.Posehold.eval(),
		flipX=bool(settings.Poseflipx.eval()), zones=settings.Posezones.eval(),
		zoneMargin=settings.Posezonemargin.eval(),
		jumpSensitivity=settings.Posejump.eval() if settings['Posejump'] is not None else 1.0,
		energySmooth=settings.Poseenergysmooth.eval() if settings['Poseenergysmooth'] is not None else 0.3)
	scriptOp.clear()
	scriptOp.isTimeSlice = False
	scriptOp.numSamples = 1
	for name in signals.SIGNALS:
		scriptOp.appendChan(name)[0] = values[name]


def _matchMediapipeCooking(wanted):
	"""MediaPipe (and its browser) runs only while Source is Camera. pose_settings switches it on a change;
	this also covers a project opened with Source already on Camera. It also
	keeps MediaPipe's segmentation matching the Body Mask toggle, its overlay
	drawing off (a clean picture for the visuals), its picture size on Tracking Size
	and its webcam on the Device."""
	settings = op('pose_settings').module
	if not settings.mediapipeRunningMatches(wanted):
		run('args[0].setMediapipeRunning(args[1])', settings, wanted, delayFrames=1)
	plugin = op('mediapipe/MediaPipe')
	mask = bool(parent.Inputs.par.Posemask.eval())
	if wanted and plugin is not None and plugin.par.Detectsegments.eval() != mask:
		run('args[0].par.Detectsegments = args[1]', plugin, mask, delayFrames=1)
	if wanted and plugin is not None:
		width = int(parent.Inputs.par.Posesize.eval() or 1280)   # Tracking Size: smaller is faster
		if int(plugin.par.Resolutionw.eval()) != width:
			run('args[0].par.Resolutionw = args[1]; args[0].par.Resolutionh = args[1] * 9 // 16',
				plugin, width, delayFrames=1)
		if plugin.par.Showoverlays.eval():
			run('args[0].par.Showoverlays = False', plugin, delayFrames=1)
		if absTime.frame % 60 == 0:
			# The browser lists its webcams only once MediaPipe runs: match the Device again.
			op('pose_settings').module.applyWebcam()
