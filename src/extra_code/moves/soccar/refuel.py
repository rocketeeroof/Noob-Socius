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

class refuel():
    def __init__(self, boost_pad_preference, target_pos, allow_driving_outward = False):
        self.boost_pad_preference = boost_pad_preference
        self.target_pos = target_pos
        self.allow_driving_outward = allow_driving_outward
        self.target_pad = None

    def get_pad(self, packet: superpacket, self_in_packet: basic_self_transfer):
        '''
        Get the best boost pad for the occasion.
        '''
        turn_r = 12500 / 11
        best_score = math.inf
        self.target_pad = None
        if self_in_packet.boost < 100:
            for i in range(len(packet.boost_pad_info.field)):
                boost_pos = Vec3(packet.boost_pad_info.field[i].location)
                is_full_boost = packet.boost_pad_info.field[i].is_full_boost
                offset = (self.target_pos - boost_pos).flat()
                offset_before = (boost_pos - self_in_packet.car_location).flat()
                total_d = offset_before.length() + offset.length() + (1 - math.cos(safe_angle(offset, offset_before))) * 2300
                if self.allow_driving_outward == True or (offset.length() < (self_in_packet.car_location - boost_pos).flat().length() and offset.dot((self_in_packet.car_location - boost_pos).flat()) < 0):
                    if (bool(is_full_boost) * 2 - 1) * self.boost_pad_preference >= 0 and (offset_before.length() / 2300 >= packet.boost_pad_info.packet[i].timer or packet.boost_pad_info.packet[i].is_active == True):
                        score = total_d * min(100 - self_in_packet.boost, 12 + 88 * bool(is_full_boost))
                        if score < best_score:
                            best_score = score
                            self.target_pad = i

    def update_target(self, packet: superpacket, self_in_packet: basic_self_transfer):
        '''
        Boost pad reassigned if the current target is no longer viable.
        '''
        if self.target_pad == None:
            self.get_pad(packet, self_in_packet)
        elif packet.boost_pad_info.packet[self.target_pad].is_active == False or (self_in_packet.car_location - Vec3(packet.boost_pad_info.field[self.target_pad].location)).flat().length() / 2300 < packet.boost_pad_info.packet[self.target_pad].timer:
            self.get_pad(packet, self_in_packet)

    def drive_to_pad(self, packet, self_in_packet):
        '''
        Drive to a boost pad, or the assigned target if there is none.
        '''
        print(self.target_pad)
        if self.target_pad != None:
            packet.controller.basic_drive_to(self_in_packet, Vec3(packet.boost_pad_info.field[self.target_pad].location), 1, self_in_packet.boost > 88 * bool(packet.boost_pad_info.field[self.target_pad].is_full_boost == False))
        else:
            packet.controller.basic_drive_to(self_in_packet, self.target_pos, 1, False)

    def run(self, packet: superpacket):
        self_in_packet = basic_self_transfer(packet)
        self.update_target(packet, self_in_packet)
        self.drive_to_pad(packet, self_in_packet)
        if self.target_pad != None:
            packet.abstract_info.render.add_point(Vec3(packet.boost_pad_info.field[self.target_pad].location), 0.01, 0.01, packet.abstract_info.render.renderer.white)
        else:
            packet.abstract_info.render.add_point(self.target_pos, 0.01, 0.01, packet.abstract_info.render.renderer.white)