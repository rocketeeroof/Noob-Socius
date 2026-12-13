from scummy_util.superpacket import superpacket
from extra_code.transfer_packets import *
from scummy_util.moremath import *
from util.orientation import Orientation
from extra_code.carread import air_pos

class kickoff():
    def __init__(self):
        self.kickoff_type = "Normal"

    def prepare_jump(self, packet, transfer: basic_self_transfer):
        # 
        my_car = packet.car_info.players[packet.car_info.index]
        # 
        on_ground = str(packet.car_info.players[packet.car_info.index].air_state) == "AirState.OnGround"
        single_jumping = str(packet.car_info.players[packet.car_info.index].air_state) == "AirState.Jumping"
        if transfer.car_velocity.length() * 2 >= transfer.car_location.flat().length():
            packet.controller.set_jump_safe(on_ground or single_jumping or my_car.last_input.jump == False, my_car)

    def predict_point_dir(self, packet: superpacket, transfer: basic_self_transfer):
        for i in range(1, 721, 1):
            bpos = Vec3(packet.ball_info.ball_states[i - 1].physics.location)
            cpos = air_pos(transfer.car_location, transfer.car_velocity, i / 120)
            if cpos.dist(bpos) <= 2975 / 6 * (i / 120)**2:
                break
        return bpos - cpos

    def run(self, packet: superpacket):
        self_in_packet = basic_self_transfer(packet)
        packet.controller.basic_drive_to(self_in_packet, Vec3(0, 0, 0), 1, self_in_packet.boost >= 20 or packet.car_info.players[packet.car_info.index].has_double_jumped == True)
        point_to_dir = self.predict_point_dir(packet, self_in_packet)
        packet.controller.point_at_dir(point_to_dir, Orientation(self_in_packet.car_rotation).forward, self_in_packet.car_rotation, packet.abstract_info.saved_values.rot_vel)
        if self_in_packet.my_car.has_double_jumped == False:
            self.prepare_jump(packet, self_in_packet)
        elif self_in_packet.boost == 0:
            packet.controller.set_roll(1)