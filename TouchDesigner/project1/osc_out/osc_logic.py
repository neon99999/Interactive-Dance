"""Input signals -> OSC messages for the projection rig (address list v0.2).

Pure Python with no TouchDesigner imports, so it is unit-tested in plain
Python (tests/test_osc_logic.py). osc_frame calls Sender.step() once a frame
and sends what it returns through the OSC Out DAT.

The address list is agreed with the Projection Mapping Rig in
global-knowledge/coms/dance-workshop--projection-mapping-rig/osc-addresses.md.
Addresses are named by input type, not by project. Never rename one: add a
new address and raise VERSION instead.

  continuous  values 0-1, sent at the Rate while their source is on
  states      sent when they change, and again with each ping (once a second)
              so a rig started later still learns them
  events      sent once, when they happen (a hit, a button press, a note)
"""

import collections
import math

VERSION = '0.4'   # 0.3: /pose/level, lean, handx_l, handx_r, jump. 0.4: /pose/size
WEARABLES = (1, 2, 3)

# Wearable signal -> its raw range; sent as 0-1.
WEARABLE_CONTINUOUS = {
	'pitch': (-90.0, 90.0), 'roll': (-180.0, 180.0), 'act': (0.0, 1.0),
	'gx': (-500.0, 500.0), 'gy': (-500.0, 500.0), 'gz': (-500.0, 500.0)}
WEARABLE_STATES = ('still', 'live')
WEARABLE_EVENTS = ('hit', 'btn')   # the wearable holds the flag at 1 for about 120 ms
HITDIR_MAX = 6

POSE_CONTINUOUS = {'x': 'pose_x', 'hand_l': 'pose_hand_l', 'hand_r': 'pose_hand_r',
	'spread': 'pose_spread', 'energy': 'pose_energy',
	'handx_l': 'pose_handx_l', 'handx_r': 'pose_handx_r', 'level': 'pose_level', 'lean': 'pose_lean',
	'size': 'pose_size'}
POSE_STATES = {'present': 'pose_present', 'zone': 'pose_zone'}
POSE_EVENTS = {'jump': 'pose_jump'}   # pose_jump holds 1 for about 150 ms
CAMERA_CONTINUOUS = {'motion': 'camera_motion', 'left': 'camera_left', 'right': 'camera_right'}

PING_INTERVAL_S = 1.0


def channelNames():
	"""Every input channel the sender reads (the select CHOP keeps only these)."""
	names = []
	for n in WEARABLES:
		names += ['serial_w%d_%s' % (n, s) for s in
			list(WEARABLE_CONTINUOUS) + list(WEARABLE_STATES) + list(WEARABLE_EVENTS) + ['hitdir']]
	return (names + list(POSE_CONTINUOUS.values()) + list(POSE_STATES.values()) + list(POSE_EVENTS.values())
		+ list(CAMERA_CONTINUOUS.values()))


def receiverOff(signals):
	"""Signals while the wearable receiver is not read: every wearable live 0 and still 0, no other wearable channels.

	The receiver's channels keep their last values when it stops. Dropping them
	all also dropped live, so the rig never heard live 0 and kept the old
	values. With live 0 the rig learns it (on the change and with each ping),
	and continuousMessages sends no stale values."""
	out = {k: v for k, v in signals.items() if not k.startswith('serial_')}
	for n in WEARABLES:
		out[_wearable(n, 'live')] = 0.0
		out[_wearable(n, 'still')] = 0.0
	return out


def scale(value, low, high):
	"""Raw value -> 0-1 over low..high, clamped."""
	if high == low:
		return 0.0
	return min(1.0, max(0.0, (float(value) - low) / (high - low)))


def _wearable(n, name):
	return 'serial_w%d_%s' % (n, name)


def continuousMessages(signals):
	"""[(address, [value])] for every continuous signal that is present.

	A wearable whose live flag is 0 and the pose while nobody is seen send no
	continuous values: they would only repeat the last stale ones."""
	out = []
	for n in WEARABLES:
		if not _isOn(signals.get(_wearable(n, 'live'), 1)):
			continue   # wearable quiet: its last values are stale
		for name, (low, high) in WEARABLE_CONTINUOUS.items():
			chan = _wearable(n, name)
			if chan in signals:
				out.append(('/wearable/%d/%s' % (n, name), [scale(signals[chan], low, high)]))
	for name, chan in POSE_CONTINUOUS.items():
		if chan in signals and _isOn(signals.get('pose_present', 1)):
			out.append(('/pose/' + name, [scale(signals[chan], 0.0, 1.0)]))
	for name, chan in CAMERA_CONTINUOUS.items():
		if chan in signals:
			out.append(('/camera/' + name, [scale(signals[chan], 0.0, 1.0)]))
	return out


def _isOn(value):
	return value is not None and float(value) > 0.5


def changeMessages(signals, prev):
	"""States that changed and events that started since prev: [(address, args)]."""
	out = []
	for n in WEARABLES:
		for name in WEARABLE_STATES:
			chan = _wearable(n, name)
			if chan in signals:
				value = int(_isOn(signals[chan]))
				if chan not in prev or int(_isOn(prev[chan])) != value:
					out.append(('/wearable/%d/%s' % (n, name), [value]))
		for name in WEARABLE_EVENTS:
			chan = _wearable(n, name)
			if chan in signals and _isOn(signals[chan]) and not _isOn(prev.get(chan)):
				if name == 'hit':
					direction = int(min(HITDIR_MAX, max(0, round(float(signals.get(_wearable(n, 'hitdir'), 0))))))
					out.append(('/wearable/%d/hit' % n, [1, direction]))
				else:
					out.append(('/wearable/%d/%s' % (n, name), [1]))
	for name, chan in POSE_STATES.items():
		if chan in signals:
			value = int(round(float(signals[chan])))
			if chan not in prev or int(round(float(prev[chan]))) != value:
				out.append(('/pose/' + name, [value]))
	for name, chan in POSE_EVENTS.items():
		if chan in signals and _isOn(signals[chan]) and not _isOn(prev.get(chan)):
			out.append(('/pose/' + name, [1]))
	return out


def stateMessages(signals):
	"""Every state that is present, whether it changed or not: [(address, [value])]."""
	return changeMessages({k: v for k, v in signals.items() if not _isEvent(k)}, {})


def _isEvent(chan):
	return any(chan.endswith('_' + name) for name in WEARABLE_EVENTS) or chan in POSE_EVENTS.values()


def beatOf(seconds, bpm):
	"""Beat number (1 = the first beat) at a song time; 0 without a tempo."""
	if bpm <= 0:
		return 0
	return int(math.floor(max(0.0, seconds) * bpm / 60.0)) + 1


class Sender:
	"""Turns each frame's inputs into the OSC messages to send. Keeps what was last sent."""

	def __init__(self):
		self.reset()

	def reset(self):
		self.prevSignals = {}
		self.prevClock = {}
		self.lastContinuous = None
		self.lastPing = None

	def step(self, now, signals, clock, rate=60.0):
		"""now: seconds; signals: {channel: value}; clock: play, time, bpm, phase, notes. -> [(address, args)]."""
		out = []
		ping = self.lastPing is None or now - self.lastPing >= PING_INTERVAL_S
		if ping:
			self.lastPing = now
			out.append(('/inputs/ping', [1]))
			out.append(('/inputs/version', [VERSION]))
		changes = changeMessages(signals, self.prevSignals)
		if ping:
			sent = set(a for a, _ in changes)
			changes += [m for m in stateMessages(signals) if m[0] not in sent]
		out += changes
		out += self._clockEvents(clock, ping)
		interval = 1.0 / rate if rate > 0 else 0.0
		if self.lastContinuous is None or now - self.lastContinuous >= interval - 1e-6:
			self.lastContinuous = now
			out += continuousMessages(signals)
			out.append(('/clock/time', [float(clock.get('time', 0.0))]))
		self.prevSignals = dict(signals)
		return out

	def _clockEvents(self, clock, resend=False):
		out = []
		prev = {} if resend else self.prevClock
		play = int(bool(clock.get('play', 0)))
		if prev.get('play') != play:
			out.append(('/clock/play', [play]))
		phase = int(clock.get('phase', 0))
		if phase and prev.get('phase') != phase:
			out.append(('/show/phase', [phase]))
		beat = beatOf(float(clock.get('time', 0.0)), float(clock.get('bpm', 0.0))) if play else 0
		if beat and beat != self.prevClock.get('beat'):
			out.append(('/clock/beat', [beat]))
		for note in clock.get('notes', ()):
			out.append(('/midi/note', [int(note)]))
		self.prevClock = {'play': play, 'phase': phase, 'beat': beat}
		return out


def testSignals(now):
	"""Made-up signals for every input, so the rig can be tested with no sensors or camera."""
	s = {}
	for n in WEARABLES:
		t = now + n * 0.7
		s[_wearable(n, 'live')] = 1
		s[_wearable(n, 'pitch')] = 60.0 * math.sin(t * 0.8)
		s[_wearable(n, 'roll')] = 120.0 * math.sin(t * 0.5)
		s[_wearable(n, 'act')] = 0.5 + 0.5 * math.sin(t * 1.3)
		for i, axis in enumerate(('gx', 'gy', 'gz')):
			s[_wearable(n, axis)] = 200.0 * math.sin(t * (1.0 + i * 0.4))
		s[_wearable(n, 'still')] = 1 if math.sin(t * 0.3) > 0.7 else 0
		s[_wearable(n, 'hit')] = 1 if (t % 2.0) < 0.12 else 0          # a hit every 2 s
		s[_wearable(n, 'hitdir')] = int(t / 2.0) % (HITDIR_MAX + 1)
		s[_wearable(n, 'btn')] = 1 if (t % 5.0) < 0.12 else 0          # a press every 5 s
	x = 0.5 + 0.45 * math.sin(now * 0.2)
	s['pose_present'] = 1
	s['pose_x'] = x
	s['pose_hand_l'] = 0.5 + 0.5 * math.sin(now * 0.9)
	s['pose_hand_r'] = 0.5 + 0.5 * math.cos(now * 0.7)
	s['pose_spread'] = 0.5 + 0.5 * math.sin(now * 0.4)
	s['pose_energy'] = 0.5 + 0.5 * math.sin(now * 1.7)
	s['pose_zone'] = min(5, int(x * 5) + 1)
	s['pose_handx_l'] = 0.5 + 0.4 * math.sin(now * 0.6)
	s['pose_handx_r'] = 0.5 + 0.4 * math.cos(now * 0.5)
	s['pose_level'] = 0.5 + 0.5 * math.sin(now * 0.3)
	s['pose_lean'] = 0.5 + 0.4 * math.sin(now * 0.45)
	s['pose_size'] = 0.5 + 0.4 * math.sin(now * 0.25)
	s['pose_jump'] = 1 if (now % 4.0) < 0.15 else 0				   # a jump every 4 s
	s['camera_motion'] = 0.5 + 0.5 * math.sin(now * 2.1)
	s['camera_left'] = 0.5 + 0.5 * math.sin(now * 1.1)
	s['camera_right'] = 0.5 + 0.5 * math.cos(now * 1.1)
	return s


# ---------------------------------------------------------------- message log
# Show Messages (osc_out OSC page): the latest value of every address, grouped,
# and the last events (hits, buttons, notes, beats, phase, and states that changed).

EVENT_ADDRESSES = ('/clock/beat', '/midi/note')   # play and phase are states: logged when they change
EVENT_NAMES = ('hit', 'btn', 'jump')
LOG_EVENTS = 12


def _fmt(value):
	if isinstance(value, float):
		return ('%.2f' % value).lstrip('0') if 0.0 <= value < 1.0 else '%.2f' % value
	return str(value)


class MessageLog:
	"""Remembers what was sent, for the status page. Pure Python."""

	def __init__(self):
		self.values = {}
		self.events = collections.deque(maxlen=LOG_EVENTS)

	def record(self, messages, stamp):
		"""messages: [(address, args)] sent this frame; stamp: a short time text."""
		for address, args in messages:
			text = ' '.join(_fmt(a) for a in args)
			name = address.rsplit('/', 1)[-1]
			is_event = address in EVENT_ADDRESSES or name in EVENT_NAMES
			changed_state = (not is_event and address not in ('/inputs/ping', '/inputs/version', '/clock/time')
				and not isinstance(args[0], float) and self.values.get(address) != text)
			if is_event or changed_state:
				self.events.appendleft('%s  %s %s' % (stamp, address, text))
			self.values[address] = text

	def lines(self):
		"""Grouped latest values, then the last events (newest first)."""
		groups = collections.OrderedDict()
		order = ('/wearable', '/pose', '/camera', '/clock', '/midi', '/show', '/inputs')
		def key(address):
			first = '/' + address.split('/')[1]
			return (order.index(first) if first in order else len(order), address)
		for address in sorted(self.values, key=key):
			head, name = address.rsplit('/', 1)
			groups.setdefault(head, []).append('%s %s' % (name, self.values[address]))
		out = ['%s  %s' % (head, '  '.join(items)) for head, items in groups.items()]
		out += ['', 'EVENTS'] + list(self.events)
		return out
