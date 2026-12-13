from scummy_util.superpacket import superpacket
from extra_code.transfer_packets import *
from scummy_util.moremath import *
from util.orientation import Orientation
from extra_code.carread import air_pos

class kickoff():
    def __init__(self):
        self.kickoff_type = "Normal"

    def prepare_jump(self, packet, transfer: basic_self_transfer):
        if transfer.car_velocity.length() >= 800:
            packet.controller.set_jump(True)

    def predict_point_dir(self, packet: superpacket, transfer: basic_self_transfer):
        for i in range(1, 721, 1):
            bpos = Vec3(packet.ball_info.ball_states[i - 1].physics.location)
            cpos = air_pos(transfer.car_location, transfer.car_velocity, i / 120)
            if cpos.dist(bpos) <= 2975 / 6 * (i / 120)**2:
                break
        return bpos - cpos

    def run(self, packet: superpacket):
        self_in_packet = basic_self_transfer(packet)
        packet.controller.basic_drive_to(self_in_packet, Vec3(0, 0, 0), 1, True)
        if str(self_in_packet.my_car.air_state) != "AirState.DoubleJumped":
            self.prepare_jump(packet, self_in_packet)
        point_to_dir = self.predict_point_dir(packet, self_in_packet)
        packet.controller.point_at_dir(point_to_dir, Orientation(self_in_packet.car_rotation).forward, self_in_packet.car_rotation, packet.abstract_info.saved_values.rot_vel)