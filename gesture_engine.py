from enum import Enum, auto


class GestureMode(Enum):
    IDLE        = auto()
    DRAW        = auto()
    ERASE       = auto()
    GRAB        = auto()
    PINCH_SCALE = auto()
    SELECT      = auto()
    CLEAR       = auto()


PINCH_THRESHOLD = 0.06


class GestureEngine:
    def __init__(self):
        self.mode      = GestureMode.IDLE
        self._prev     = GestureMode.IDLE
        self.pinch_dist      = 1.0
        self._prev_pinch     = 1.0

    def update(self, finger_states, pinch_dist, raw_landmarks):
        self._prev       = self.mode
        self._prev_pinch = self.pinch_dist
        self.pinch_dist  = pinch_dist

        thumb, index, middle, ring, pinky = finger_states
        fingers_up = sum(finger_states)

        # Pinch scale — thumb and index very close
        if pinch_dist < PINCH_THRESHOLD:
            self.mode = GestureMode.PINCH_SCALE

        # Draw — index finger only
        elif index and not middle and not ring and not pinky:
            self.mode = GestureMode.DRAW

        # Erase — index + middle only
        elif index and middle and not ring and not pinky:
            self.mode = GestureMode.ERASE

        # Clear — pinky only
        elif pinky and not index and not middle and not ring:
            self.mode = GestureMode.CLEAR

        # SELECT — 3 or more fingers up (much easier than needing all 5)
        elif fingers_up >= 3:
            self.mode = GestureMode.SELECT

        # Grab — fist or thumb only
        elif fingers_up == 0 or fingers_up == 1:
            self.mode = GestureMode.GRAB

        else:
            self.mode = GestureMode.IDLE

        return self.mode

    def scale_delta(self):
        if self._prev_pinch == 0:
            return 1.0
        return self._prev_pinch / max(self.pinch_dist, 0.001)

    def mode_changed(self):
        return self.mode != self._prev