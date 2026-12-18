from extra_code.extrafunc import get_acceleration, get_acceleration_boostless
from extra_code.carread import newJumpTime as jump_time
from extra_code.carread import max_jump_height
from extra_code.transfer_packets import *
from scummy_util.superpacket import superpacket
from util.orientation import Orientation
from util.orientation import Rotator
from scummy_util.moremath import safe_angle
from extra_code.carread import air_pos, offset_out_of_cube
import math

class drive_to():
    def __init__(self, target, boost_preserved: int, flip_allowed: bool, stop: bool, forward_preference: int):
        self.target = target
        self.boost_preserved = boost_preserved
        self.flip_allowed = flip_allowed
        self.stop = stop
        self.forward_preference = forward_preference

    def get_throttle(self, packet: superpacket, self_in_packet: basic_self_transfer):
        car_direction = Orientation(self_in_packet.car_rotation)
        # Base throttle
        base_throttle = self.forward_preference
        if self.forward_preference == 0:
            base_throttle = (self.target - self_in_packet.car_location).dot(car_direction.forward)
        use_boost = base_throttle == 1 and self_in_packet.boost > self.boost_preserved
        # Brakng
        brake_throttle = base_throttle
        if (self.target - self_in_packet.car_location).flat().length() <= self_in_packet.car_velocity.length()**2 / 6000 + 50:
            if self_in_packet.car_velocity.dot(self.target - self_in_packet.car_location) > 0:
                brake_throttle = bool(self_in_packet.car_velocity.dot(car_direction.forward) < -10) - bool(self_in_packet.car_velocity.dot(car_direction.forward) > 10)
                use_boost = False
        return brake_throttle, use_boost

    def run(self, packet: superpacket):
        self_in_packet = basic_self_transfer(packet)
        used_throttle, used_boost = self.get_throttle(packet, self_in_packet)
        packet.controller.basic_drive_to(self_in_packet, self.target, used_throttle, used_boost)
