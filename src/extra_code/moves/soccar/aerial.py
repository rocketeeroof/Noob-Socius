from extra_code.extrafunc import get_acceleration, get_acceleration_boostless
from extra_code.carread import newJumpTime as jump_time
from extra_code.carread import max_jump_height
from extra_code.transfer_packets import *
from scummy_util.superpacket import superpacket
from util.orientation import Orientation
from util.orientation import Rotator
from extra_code.carread import air_pos, offset_out_of_cube
import math

from extra_code.moves.soccar.straight_ball_shot import straight_ball_shot

class aerial():
    def __init__(self, double_jump):
        self.double_jump = double_jump
        self.boost_strength = 2975 / 3

    def get_double_jump(self):
        return self.double_jump == True

    def aim_at_goal(self, bpos, bvel, goal_pos):
        y_dev = abs(bpos.y - goal_pos.y)
        gpos = goal_pos + Vec3(0, 0, y_dev * min(y_dev / 5120, 1))
        offset = bpos + (bpos - gpos).rescale(92.75)
        return offset

    def air_prediction(self, self_in_packet: basic_self_transfer, bpos, bvel, target_func, tick_nr, double_jump, goal_pos):
        car_location = self_in_packet.car_location
        car_velocity = self_in_packet.car_velocity
        air_location = air_pos(car_location, car_velocity, tick_nr / 120)
        d = air_location.dist(bpos)
        return max(self.boost_strength * (tick_nr / 120)**2, 10) >= d
        
    def predict_ball(self, packet: superpacket, target_func):
        self_in_packet = basic_self_transfer(packet)
        car_location = self_in_packet.car_location
        team_side = self_in_packet.my_car.team * 2 - 1
        goal_pos = Vec3(0, -team_side * 5120, 0)
        double_jump = self.double_jump
        # 
        for i1 in range(5, 720, 6):
            tick_nr = i1 + 1
            bpos = Vec3(packet.ball_info.ball_states[i1].physics.location)
            bvel = Vec3(packet.ball_info.ball_states[i1].physics.velocity)
            cond = self.air_prediction(self_in_packet, bpos, bvel, target_func, tick_nr, double_jump, goal_pos)
            if cond == True:
                for i2 in range(i1 - 5, i1 + 1):
                    tick_nr = i2 + 1
                    bpos = Vec3(packet.ball_info.ball_states[i2].physics.location)
                    bvel = Vec3(packet.ball_info.ball_states[i2].physics.velocity)
                    cond = self.air_prediction(self_in_packet, bpos, bvel, target_func, tick_nr, double_jump, goal_pos)
                    if cond == True:
                        bpos2 = Vec3(packet.ball_info.ball_states[i2 - 1].physics.location)
                        bvel2 = Vec3(packet.ball_info.ball_states[i2 - 1].physics.velocity)
                        return tick_nr
        return tick_nr

    def flip_into_ball(self, packet: superpacket, self_in_packet: basic_self_transfer):
        length = 65
        width = 40
        height = 20
        threshold = 100
        ball_location = Vec3(packet.ball_info.balls[0].physics.location)
        ball_location_2 = Vec3(packet.ball_info.ball_states[1].physics.location)
        ball_location_4 = Vec3(packet.ball_info.ball_states[3].physics.location)
        car_direction = Orientation(self_in_packet.car_rotation)
        offset = (ball_location - self_in_packet.car_location)
        offset_2 = (ball_location_2 - air_pos(self_in_packet.car_location, self_in_packet.car_velocity, 1 / 60))
        offset_4 = (ball_location_4 -air_pos(self_in_packet.car_location, self_in_packet.car_velocity, 2 / 60))
        # Adjust the offset to fit a cubic hitbox
        offset = offset_out_of_cube(offset, car_direction, length, width, height)
        offset_2 = offset_out_of_cube(offset_2, car_direction, length, width, height)
        offset_4 = offset_out_of_cube(offset_4, car_direction, length, width, height)
        # 
        if offset_4.length() <= threshold or offset_2.length() <= threshold or offset.length() <= threshold:
            packet.controller.set_jump(packet.car_info.players[packet.car_info.index].has_jumped == True and not packet.controller.controls.jump)
            if packet.controller.controls.jump == True:
                pitch_angle = car_direction.forward.ang_to(offset.flat())
                yaw_angle = car_direction.right.ang_to(offset.flat())
                packet.controller.set_pitch(-(1 - bool(pitch_angle >= math.pi / 4) - bool(pitch_angle >= 3 * math.pi / 4)))
                packet.controller.set_yaw(1 - bool(yaw_angle >= math.pi / 4) - bool(yaw_angle >= 3 * math.pi / 4))

    def run(self, packet: superpacket):
        self_in_packet = basic_self_transfer(packet)
        tick_nr = self.predict_ball(packet, self.aim_at_goal)
        offset = Vec3(packet.ball_info.ball_states[tick_nr - 1].physics.location) - air_pos(self_in_packet.car_location, self_in_packet.car_velocity, tick_nr / 120)
        packet.controller.point_at_dir(offset, Orientation(self_in_packet.car_rotation).forward, self_in_packet.car_rotation, packet.abstract_info.saved_values.rot_vel)
        single_jumping = str(packet.car_info.players[packet.car_info.index].air_state) == "AirState.Jumping"
        on_ground = str(packet.car_info.players[packet.car_info.index].air_state) == "AirState.OnGround"
        if on_ground == False:
            to_boost = Orientation(self_in_packet.car_rotation).forward.ang_to(offset) <= math.pi / 2
        else:
            to_boost = False
        packet.controller.basic_drive_to(self_in_packet, Vec3(packet.ball_info.ball_states[tick_nr - 1].physics.location), 1 - 2 * bool(offset.dot(Orientation(self_in_packet.car_rotation).forward) < 0), to_boost)
        packet.controller.set_jump_safe(on_ground and abs(packet.controller.controls.steer) <= 0.1 or single_jumping or (on_ground == False and self_in_packet.my_car.last_input.jump == False and self.get_double_jump()), packet.car_info.players[packet.car_info.index])