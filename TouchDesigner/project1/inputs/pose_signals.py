"""Body tracking signals from the MediaPipe plugin's pose landmarks.

Pure Python with no TouchDesigner imports, so it is unit-tested in plain
Python (tests/test_pose_signals.py). pose_chop_callbacks feeds it the pose
results text from the plugin every frame.

Landmarks are in image coordinates: x 0-1 left to right, y 0-1 top to
bottom. Left and right are the dancer's own. MediaPipe names them for an
unmirrored picture; the plugin mirrors the webcam (its Flip, Wflip, is on),
which swaps them, so pose_chop puts them back with swapSides.
Sizes are measured in torso lengths (shoulders to hips), so the values stay
the same whether the dancer is near the camera or far from it. When the hips
are out of the picture (a close webcam), the torso is estimated from the
shoulder width; the shoulders must be seen.

Signals, 0-1 unless noted:
  pose_present  1 while a dancer is seen
  pose_x        where the dancer is across the picture (hips), 0 left, 1 right
  pose_hand_l   left hand height: 0 at the hips, 0.5 one torso above, 1 two torsos above
  pose_hand_r   right hand height, the same scale
  pose_handx_l  left hand across, from the body: 0.5 in line with the hips, 0 or 1
                the arm stretched out to the side (picture left 0, right 1)
  pose_handx_r  right hand across, the same scale
  pose_spread   distance between the hands: 0 together, 1 arms stretched wide
  pose_level    how high the body is: 0 a deep crouch, 1 standing (hips to ankles)
  pose_lean     the upper body's tilt: 0.5 upright, 0 leaning 45 degrees to the
                picture left, 1 to the picture right
  pose_jump     1 for JUMP_HOLD seconds when a jump starts (both ankles, or the
                hips when the ankles are not seen, rise fast), else 0. An event:
                it is not smoothed.
  pose_energy   how much the arms, legs and head are moving
  pose_size     how big the body is in the picture, so how near the camera:
				0 far (torso SIZE_FAR of the picture), 1 near (SIZE_NEAR)
  pose_zone     which stage zone the dancer is in, 1 to the number of zones
                (counted from pose_x = 0); 0 when nobody is seen
  pose_zone1 .. pose_zone5   1 while the dancer is in that zone, else 0

Flip Left/Right reverses pose_x, pose_handx_l/r and pose_lean together.

Zones split pose_x into equal parts. To stop a dancer standing on a border
from flickering between two zones, the dancer must cross the border by the
zone margin before the zone changes.
"""

import json
import math

NOSE = 0
L_SHOULDER, R_SHOULDER = 11, 12
L_WRIST, R_WRIST = 15, 16
L_HIP, R_HIP = 23, 24
L_KNEE, R_KNEE = 25, 26
L_ANKLE, R_ANKLE = 27, 28
# Head, elbows, wrists, knees and ankles: the points whose movement counts as energy.
ENERGY_POINTS = (0, 13, 14, 15, 16, 25, 26, 27, 28)
NUM_LANDMARKS = 33

MAX_ZONES = 5
ZONE_SIGNALS = ('pose_zone',) + tuple('pose_zone%d' % i for i in range(1, MAX_ZONES + 1))
SIGNALS = ('pose_present', 'pose_x', 'pose_hand_l', 'pose_hand_r', 'pose_spread', 'pose_energy',
	'pose_handx_l', 'pose_handx_r', 'pose_level', 'pose_lean', 'pose_jump', 'pose_size') + ZONE_SIGNALS
FLIPPED = ('pose_x', 'pose_handx_l', 'pose_handx_r', 'pose_lean')   # reversed by Flip Left/Right
MIN_VISIBILITY = 0.5   # below this a landmark is treated as not seen
MIN_TORSO = 0.02       # a smaller torso (fraction of the picture) is noise, not a dancer
SPAN_TORSOS = 2.8      # wrist-to-wrist distance with arms stretched wide, in torso lengths
TORSO_PER_SHOULDER = 1.3  # torso length / shoulder width, used when the hips are not seen
# Average movement in torso lengths per second that reads as 1. It was 3.0 while
# energy was measured per frame, which read about twice too high; 1.5 keeps the
# same feel.
ENERGY_FULL = 1.5
# Landmark jitter: a point standing still moves about this much (torso lengths)
# between results. It is taken off each point's movement, so stillness reads 0.
ENERGY_JITTER = 0.02
REACH_TORSOS = 1.4     # hips-to-wrist distance across with the arm stretched out to the side
# Level: hips-to-ankles height in torso lengths. Standing is about 1.6; a deep
# crouch about 0.5 (estimates from body proportions; check with a dancer).
LEVEL_LOW, LEVEL_HIGH = 0.5, 1.6
KNEE_PER_ANKLE = 0.5   # hips-to-knees height / hips-to-ankles height, when the ankles are not seen
LEAN_FULL_DEG = 45.0   # upper-body tilt that reads as 0 or 1
# Size: torso length as a fraction of the picture. About 0.1 is a dancer far
# back with the whole body in the picture; 0.5 is close to the camera (estimates;
# check in the room).
SIZE_FAR, SIZE_NEAR = 0.1, 0.5
JUMP_SPEED = 2.0       # upward speed, in torso lengths per second, that starts a jump (sensitivity 1)
JUMP_HOLD = 0.15       # seconds pose_jump stays at 1 (like the wearable hit flag)
JUMP_REARM = 0.6       # seconds after a jump before the next one can start


def clamp01(value):
	return 0.0 if value < 0.0 else 1.0 if value > 1.0 else value


def zoneOf(x, zones, current=0, margin=0.05):
	"""The zone (1..zones) that x (0-1) is in, keeping current until x is margin past its border."""
	zones = max(1, min(MAX_ZONES, int(zones)))
	if 1 <= current <= zones:
		low, high = (current - 1) / zones, current / zones
		if low - margin <= x <= high + margin:
			return current
	return min(zones, max(1, int(x * zones) + 1))


def parsePose(text):
	"""The first dancer's 33 landmarks as (x, y, visibility) tuples, or None if nobody is seen."""
	try:
		data = json.loads(text)
	except (ValueError, TypeError):
		return None
	if not isinstance(data, dict):
		return None
	people = (data.get('poseResults') or {}).get('landmarks') or []
	if not people or len(people[0]) < NUM_LANDMARKS:
		return None
	points = []
	for p in people[0][:NUM_LANDMARKS]:
		try:
			points.append((float(p['x']), float(p['y']), float(p.get('visibility', 1.0))))
		except (KeyError, TypeError, ValueError):
			return None
	return points


# MediaPipe's left/right landmark pairs (eyes, ears, mouth, arms, hands, legs, feet).
SIDE_PAIRS = ((1, 4), (2, 5), (3, 6), (7, 8), (9, 10)) + tuple((i, i + 1) for i in range(11, 33, 2))


def swapSides(points):
	"""The landmarks with left and right exchanged, for a mirrored picture. None stays None."""
	if not points:
		return points
	swapped = list(points)
	for left, right in SIDE_PAIRS:
		swapped[left], swapped[right] = points[right], points[left]
	return swapped


def _mid(a, b):
	return ((a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0)


def _dist(a, b):
	return math.hypot(a[0] - b[0], a[1] - b[1])


def measure(points):
	"""Unsmoothed signals for one frame, or None if no dancer is seen.

	A hand that is not seen is left out of the result (the tracker keeps its last value).
	"""
	if points is None:
		return None
	if min(points[L_SHOULDER][2], points[R_SHOULDER][2]) < MIN_VISIBILITY:
		return None
	shoulders = _mid(points[L_SHOULDER], points[R_SHOULDER])
	if min(points[L_HIP][2], points[R_HIP][2]) >= MIN_VISIBILITY:
		hips = _mid(points[L_HIP], points[R_HIP])
		torso = _dist(shoulders, hips)
	else:
		# Hips out of the picture (a close webcam): estimate them below the shoulders.
		torso = _dist(points[L_SHOULDER], points[R_SHOULDER]) * TORSO_PER_SHOULDER
		hips = (shoulders[0], shoulders[1] + torso)
	if torso < MIN_TORSO:
		return None
	values = {'pose_x': clamp01(hips[0])}
	wristL, wristR = points[L_WRIST], points[R_WRIST]
	if wristL[2] >= MIN_VISIBILITY:
		values['pose_hand_l'] = clamp01((hips[1] - wristL[1]) / (2.0 * torso))
	if wristR[2] >= MIN_VISIBILITY:
		values['pose_hand_r'] = clamp01((hips[1] - wristR[1]) / (2.0 * torso))
	if wristL[2] >= MIN_VISIBILITY and wristR[2] >= MIN_VISIBILITY:
		values['pose_spread'] = clamp01(_dist(wristL, wristR) / (SPAN_TORSOS * torso))
	for name, wrist in (('pose_handx_l', wristL), ('pose_handx_r', wristR)):
		if wrist[2] >= MIN_VISIBILITY:
			values[name] = clamp01(0.5 + (wrist[0] - hips[0]) / (2.0 * REACH_TORSOS * torso))
	# The tilt of the hips-to-shoulders line from upright (image y runs down).
	tilt = math.degrees(math.atan2(shoulders[0] - hips[0], hips[1] - shoulders[1]))
	values['pose_lean'] = clamp01(0.5 + tilt / (2.0 * LEAN_FULL_DEG))
	values['pose_size'] = clamp01((torso - SIZE_FAR) / (SIZE_NEAR - SIZE_FAR))
	hipsSeen = min(points[L_HIP][2], points[R_HIP][2]) >= MIN_VISIBILITY
	feet = _lowest(points, (L_ANKLE, R_ANKLE))
	if feet is None:
		knees = _lowest(points, (L_KNEE, R_KNEE))
		feet = None if knees is None else hips[1] + (knees - hips[1]) / KNEE_PER_ANKLE
	if hipsSeen and feet is not None:
		height = (feet - hips[1]) / torso
		values['pose_level'] = clamp01((height - LEVEL_LOW) / (LEVEL_HIGH - LEVEL_LOW))
	values['_torso'] = torso
	values['_hipsY'] = hips[1] if hipsSeen else None
	values['_anklesY'] = _bothY(points, (L_ANKLE, R_ANKLE))
	return values


def _lowest(points, indexes):
	"""The lowest (largest image y) of the seen points, or None."""
	ys = [points[i][1] for i in indexes if points[i][2] >= MIN_VISIBILITY]
	return max(ys) if ys else None


def _bothY(points, indexes):
	"""The y of each point when all of them are seen, else None."""
	if all(points[i][2] >= MIN_VISIBILITY for i in indexes):
		return tuple(points[i][1] for i in indexes)
	return None


class JumpDetector:
	"""Finds the start of a jump from the rise speed between body tracking results.

	Both ankles must rise fast (standing up from a crouch moves the hips but not
	the feet); with the ankles out of the picture the hips are used.
	"""

	def __init__(self):
		self.reset()

	def reset(self):
		self.last = None        # (time, hips y, ankles y) of the last new result
		self.firedAt = None

	def update(self, now, hipsY, anklesY, sensitivity=1.0):
		"""1.0 while a jump is held, else 0.0. Call once a frame; a repeated result is ignored."""
		sample = (hipsY, anklesY)
		if self.last is not None and sample != self.last[1:] and now > self.last[0]:
			dt = now - self.last[0]
			threshold = JUMP_SPEED / max(sensitivity, 0.05)
			if anklesY is not None and self.last[2] is not None:
				rise = min(a - b for a, b in zip(self.last[2], anklesY)) / dt
			elif hipsY is not None and self.last[1] is not None:
				rise = (self.last[1] - hipsY) / dt
			else:
				rise = 0.0
			if rise > threshold and (self.firedAt is None or now - self.firedAt > JUMP_REARM):
				self.firedAt = now
		if self.last is None or sample != self.last[1:]:
			self.last = (now, hipsY, anklesY)
		return 1.0 if self.firedAt is not None and now - self.firedAt < JUMP_HOLD else 0.0


class PoseTracker:
	"""Turns landmarks, frame by frame, into smoothed signals that hold briefly through dropouts."""

	def __init__(self):
		self.reset()

	def reset(self):
		self.values = dict.fromkeys(SIGNALS, 0.0)
		self.previous = None
		self.lastTime = None
		self.lastSeen = None
		self.jump = JumpDetector()
		self.energy = 0.0
		self.resultTime = None   # time of the last new body tracking result

	def update(self, points, now, smooth=0.1, sensitivity=1.0, hold=0.5, flipX=False, zones=3, zoneMargin=0.05,
			jumpSensitivity=1.0, energySmooth=0.3):
		"""Signals for this frame. now, smooth, energySmooth and hold are in seconds; zoneMargin is a fraction of the picture width."""
		dt = now - self.lastTime if self.lastTime is not None else 0.0
		self.lastTime = now
		found = measure(points)
		if found is None:
			if self.lastSeen is None or now - self.lastSeen > hold:
				self.values = dict.fromkeys(SIGNALS, 0.0)
				self.previous = None
				self.jump.reset()
				self.energy = 0.0
				self.resultTime = None
			self.values['pose_jump'] = 0.0
			return dict(self.values)
		self.lastSeen = now
		torso = found.pop('_torso')
		# Rise speed in torso lengths per second, so the threshold holds near or far from the camera.
		hipsY, anklesY = found.pop('_hipsY'), found.pop('_anklesY')
		jump = self.jump.update(now, None if hipsY is None else hipsY / torso,
			None if anklesY is None else tuple(y / torso for y in anklesY), jumpSensitivity)
		if flipX:
			for name in FLIPPED:
				if name in found:
					found[name] = 1.0 - found[name]
		# Energy is measured only between two different results, over the time
		# between them. The CHOP cooks every frame (60 a second) but MediaPipe
		# gives about 14 results a second: measured per frame, energy read 0 on
		# repeated frames and 4 times too high on new ones, so it was noisy.
		if self.previous is None or points != self.previous:
			if self.previous is not None and self.resultTime is not None and now > self.resultTime:
				moved = [max(0.0, _dist(points[i], self.previous[i]) / torso - ENERGY_JITTER) for i in ENERGY_POINTS
					if points[i][2] >= MIN_VISIBILITY and self.previous[i][2] >= MIN_VISIBILITY]
				if moved:
					speed = sum(moved) / len(moved) / (now - self.resultTime)
					self.energy = clamp01(speed / ENERGY_FULL * sensitivity)
			self.previous = points
			self.resultTime = now
		found['pose_energy'] = self.energy
		firstFrame = self.values['pose_present'] == 0.0
		for name, value in found.items():
			# Energy has its own, longer smoothing: it is a speed, so it jumps more than a position.
			seconds = max(smooth, energySmooth) if name == 'pose_energy' else smooth
			if firstFrame or seconds <= 0:
				alpha = 1.0
			else:
				alpha = 1.0 - math.exp(-dt / seconds) if dt > 0 else 0.0
			self.values[name] += alpha * (value - self.values[name])
		self.values['pose_present'] = 1.0
		self.values['pose_jump'] = jump
		zone = zoneOf(self.values['pose_x'], zones, int(self.values['pose_zone']), zoneMargin)
		self.values['pose_zone'] = float(zone)
		for i in range(1, MAX_ZONES + 1):
			self.values['pose_zone%d' % i] = 1.0 if i == zone else 0.0
		return dict(self.values)


TEST_JUMP_EVERY, TEST_JUMP_TIME = 6.0, 0.4   # seconds between test jumps, and in the air


def testPose(t):
	"""A made-up dancer for the Test Pattern source: walks left and right, waves the arms,
	leans from side to side, comes nearer and goes back, and jumps every TEST_JUMP_EVERY seconds.

	Returns 33 landmarks like parsePose, so the whole chain can be tried without a camera.
	"""
	cx = 0.5 + 0.25 * math.sin(t * 0.4)
	torso = 0.2 + 0.03 * math.sin(t * 0.25)   # nearer and farther
	phase = t % TEST_JUMP_EVERY
	lift = 0.08 * math.sin(math.pi * phase / TEST_JUMP_TIME) if phase < TEST_JUMP_TIME else 0.0
	shoulderY, hipY = 0.3 - lift, 0.3 + torso - lift
	lean = 0.06 * math.sin(t * 0.6)   # the shoulders sway over the hips
	points = [(cx, 0.5, 1.0)] * NUM_LANDMARKS
	half = 0.06
	points[NOSE] = (cx + lean, shoulderY - 0.1, 1.0)
	points[L_SHOULDER], points[R_SHOULDER] = (cx + lean + half, shoulderY, 1.0), (cx + lean - half, shoulderY, 1.0)
	points[L_HIP], points[R_HIP] = (cx + half * 0.8, hipY, 1.0), (cx - half * 0.8, hipY, 1.0)
	# Each arm swings from hanging down to straight up, out of step with the other.
	for side, (shoulder, elbow, wrist), phase in ((1, (L_SHOULDER, 13, L_WRIST), 0.0), (-1, (R_SHOULDER, 14, R_WRIST), 1.7)):
		angle = math.pi * (0.5 + 0.5 * math.sin(t * 1.1 + phase))  # 0 down, pi up
		sx, sy, _ = points[shoulder]
		reach = 0.3
		ex, ey = sx + side * math.sin(angle) * reach / 2, sy + math.cos(angle) * reach / 2
		wx, wy = sx + side * math.sin(angle) * reach, sy + math.cos(angle) * reach
		points[elbow] = (ex, ey, 1.0)
		points[wrist] = (wx, wy, 1.0)
	for knee, ankle, dx in ((25, 27, half), (26, 28, -half)):
		points[knee] = (cx + dx, hipY + 0.9 * torso, 1.0)
		points[ankle] = (cx + dx, hipY + 1.8 * torso, 1.0)
	return points
