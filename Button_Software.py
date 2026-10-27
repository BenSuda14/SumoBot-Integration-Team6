import time
from machine import Pin

# Placeholders: replace with your board's real code
def read_gamepad():
    """Return dict: stick_x, stick_y (-100..100); dpad_up, dpad_down, btn_b (bool)."""
    raise NotImplementedError

def motors(left, right):   # -100..100
    raise NotImplementedError

def send_ir(code):
    raise NotImplementedError

PANIC = Pin(15, Pin.IN, Pin.PULL_UP)   # placeholder pin, pressed = low
SPEED_STEPS = [100, 75, 50]
DEADZONE = 10
STEP = 8                               # ramp per loop, tune on the bench

def clamp(v):
    return max(-100, min(100, v))

def step_toward(cur, target, step):
    if cur < target:
        return min(cur + step, target)
    if cur > target:
        return max(cur - step, target)
    return cur

def ramp_toward(cur, target):
    # Going from forward to reverse (or back) passes through zero first
    if cur * target < 0:
        target = 0
    return step_toward(cur, target, STEP)

def main():
    cap = 0
    cur_l = cur_r = 0
    prev_up = prev_down = prev_b = False
    preset = None                      # (end_time, left, right)

    while True:
        g = read_gamepad()

        if PANIC.value() == 0:
            motors(0, 0)
            send_ir(0xAA)
            continue

        # Speed cap: one step per D-pad press
        if g["dpad_up"] and not prev_up and cap > 0:
            cap -= 1
        if g["dpad_down"] and not prev_down and cap < len(SPEED_STEPS) - 1:
            cap += 1
        prev_up, prev_down = g["dpad_up"], g["dpad_down"]

        # Presets: start on press, cancel if the stick moves
        stick_moved = abs(g["stick_x"]) > DEADZONE or abs(g["stick_y"]) > DEADZONE
        if preset and stick_moved:
            preset = None
        if g["btn_b"] and not prev_b and preset is None:
            side = 1 if g["stick_x"] >= 0 else -1
            preset = (time.ticks_add(time.ticks_ms(), 300), 100 * side, -100 * side)
        prev_b = g["btn_b"]

        if preset and time.ticks_diff(preset[0], time.ticks_ms()) > 0:
            motors(preset[1], preset[2])
        else:
            preset = None
            # Arcade mixing with the speed cap
            scale = SPEED_STEPS[cap] / 100
            throttle = g["stick_y"] * scale
            turn = g["stick_x"] * scale
            cur_l = ramp_toward(cur_l, clamp(throttle + turn))
            cur_r = ramp_toward(cur_r, clamp(throttle - turn))
            motors(cur_l, cur_r)

        time.sleep_ms(10)

main()
