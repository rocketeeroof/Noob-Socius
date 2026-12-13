from rlbot.flat import BallAnchor, ControllerState, GamePacket
from rlbot.flat import Rotator
from util.drive import steer_toward_target
from util.sequence import ControlStep, Sequence
from util.orientation import Orientation, relative_location
from util.vec import Vec3
from scummy_util import moremath

from scummy_util.moremath import point_toward

from rlbot_flatbuffers import CarAnchor

import math

class controller():
    def __init__(self):
        self.controls = ControllerState()
        self.active_sequence = None
    # Settings
    def set_throttle(self, throttle):
        self.controls.throttle = throttle

    def set_steer(self, steer):
        self.controls.steer = steer

    def set_pitch(self, pitch):
        self.controls.pitch = pitch

    def set_yaw(self, yaw):
        self.controls.yaw = yaw

    def set_roll(self, roll):
        self.controls.roll = roll

    def set_jump(self, jump):
        self.controls.jump = jump

    def set_jump_safe(self, jump, car):
        self.controls.jump = jump
        if car.has_double_jumped == False and car.has_jumped == True and car.has_dodged == False and car.last_input.jump == False and jump == True:
            self.set_pitch(0)
            self.set_yaw(0)
            self.set_roll(0)
            return True
        return False

    def set_boost(self, boost):
        self.controls.boost = boost

    def set_handbrake(self, handbrake):
        self.controls.handbrake = handbrake

    def set_use_item(self, use_item):
        self.controls.use_item = use_item
    # Reset
    def reset(self):
        self.controls = ControllerState()
    #
    def basic_drive_to(self, transfer, target, throttle, boost):
        '''
        Equivalent to:

        - controls.steer = steer_towards_target(my_car, ?)
        - controls.throttle = ?
        - controls.boost = ?
        '''
        self.set_steer(steer_toward_target(transfer.my_car, target))
        self.set_throttle(throttle)
        self.set_boost(boost)
    # Basic functions
    def drive_to(self, car, pos, max_speed = 2300, boost_preserved = 100, preferred_dir = 0, stop = True):
        '''
        Drive to a specific point, includes:

        * max_speed: The highest speed the car is allowed to achieve.
        * boost_preserved: The amount of boost that is NOT to be expended.
        * preferred_dir: The override for the direction (1 = forward, 0 = auto, -1 = backward) the car should drive.
        * stop: Whether the bot should stop when it reaches it's destination.
        '''
        self.set_steer(steer_toward_target(car, pos))
        car_rot = Orientation(car.physics.rotation)
        forward_velocity = relative_location(Vec3(0, 0, 0), car_rot, Vec3(car.physics.velocity)).x
        rel_pos = relative_location(Vec3(car.physics.location), car_rot, pos)
        rel_pos.z = 0
        backwards = rel_pos.x < 0
        d = rel_pos.flat().length()
        # Throttle
        if d <= 50:
            default_throttle = 1 - 2 * bool(backwards)
        else:
            default_throttle = 1 - 2 * bool(backwards and preferred_dir <= 0 or preferred_dir == -1)
        stop_throttle = bool(forward_velocity * abs(forward_velocity) / 6000 * default_throttle >= d and stop)
        if stop_throttle == 1:
            slowdown_throttle = 1
        else:
            if max_speed <= 1410:
                slowdown_throttle = bool(abs(forward_velocity) <= max_speed)
            elif max_speed < 1410:
                slowdown_throttle = (max_speed - 1400) / 10
                slowdown_throttle = slowdown_throttle + (1 - slowdown_throttle) * bool(abs(forward_velocity) <= max_speed)
            else:
                slowdown_throttle = bool(abs(forward_velocity) - 2975 / 180 <= max_speed) + bool(abs(forward_velocity) <= max_speed) - 1
        if stop_throttle == 0:
            self.set_throttle(default_throttle * slowdown_throttle)
        else:
            self.set_throttle(default_throttle * -1)
        # Boost
        if backwards == False and stop_throttle == 0 and 0 <= forward_velocity < max_speed and car.boost > boost_preserved:
            self.set_boost(True)
    # Point at
    def point_at_dir(self, aerial_front, car_direction, car_rotation, rot_vel):
        '''
        Point the car at a certain direction in the air
        '''
        p, y = point_toward(aerial_front, car_direction, car_rotation, rot_vel)
        self.set_pitch(p)
        self.set_yaw(y)

    def begin_front_flip(self, packet: GamePacket) -> ControllerState:
        self.active_sequence = Sequence(
            [
                ControlStep(duration=0.05, controls=ControllerState(jump=True)),
                ControlStep(duration=0.05, controls=ControllerState(jump=False)),
                ControlStep(
                    duration=0.2, controls=ControllerState(jump=True, pitch=-1)
                ),
                ControlStep(duration=0.45, controls=ControllerState()),
            ]
        )

        return self.active_sequence.tick(packet)

    def speed_flip(self, packet, dir):

        self.active_sequence = Sequence([
            ControlStep(duration=5/60, controls=ControllerState(steer = -dir, boost = True)),
            ControlStep(duration=1/60, controls=ControllerState(jump = True, boost = True)),
            ControlStep(duration=0.05, controls=ControllerState(jump = False, boost = True)),
            ControlStep(duration=1/60, controls=ControllerState(yaw = dir, jump = True, pitch = -1, boost = True)),
            ControlStep(duration=0.6, controls=ControllerState(pitch = 1, boost = True)),
            ControlStep(duration=0.2, controls=ControllerState(yaw = dir, roll = dir, boost = True)),
        ])

        return self.active_sequence.tick(packet)

    def cheese_flip(self, packet: GamePacket) -> ControllerState:
        self.active_sequence = Sequence(
            [
                ControlStep(duration=0.1, controls=ControllerState(throttle=1)),
                ControlStep(duration=1, controls=ControllerState(throttle=1, jump=True, pitch = 1, roll = 1))
            ]
        )

        return self.active_sequence.tick(packet)