from extra_code.extrafunc import get_acceleration, get_acceleration_boostless
from extra_code.carread import newJumpTime as jump_time
from extra_code.carread import max_jump_height
from extra_code.transfer_packets import *
from scummy_util.superpacket import superpacket
from util.orientation import Orientation
from util.orientation import Rotator
from extra_code.carread import air_pos, offset_out_of_cube
import math

def aim_at_goal(bpos, bvel, goal_pos):
    y_dev = abs(bpos.y - goal_pos.y)
    gpos = goal_pos + Vec3(0, 0, y_dev * min(y_dev / 5120, 1))
    offset = bpos + (bpos - gpos).rescale(92.75)
    return offset

def aim_at_floor_dropshot(bpos, bvel, goal_pos):
    gpos = goal_pos + Vec3(0, 0, 2000 * (1 - 2 * bool(goal_pos.y * bpos.y > 0)))
    offset = bpos + (bpos - gpos).rescale(92.75)
    return offset

class straight_ball_shot():
    def __init__(self, shot_type = "Single", func = aim_at_goal):
        self.shot_type = shot_type
        self.used_func = func

    def get_double_jump(self):
        return self.shot_type == "Double"

    def jump_prediction_eligible(self, cpos, bpos, bvel, target_func, travel_d, travel_v, i, double_jump, max_h, goal_pos):
        new_pos = target_func(bpos, bvel, goal_pos)
        return new_pos.z - 17 <= max_h

    def jump_prediction_condition(self, cpos, bpos, bvel, target_func, travel_d, travel_v, i, double_jump, max_h, goal_pos):
        new_pos = target_func(bpos, bvel, goal_pos)
        if new_pos.z - 17 <= max_h:
            jt, ja = jump_time(new_pos.z - 17, double_jump)
            jump_t = min(round(jt * 120), i)
            drive_t = i - jump_t
            d = travel_d[drive_t] + travel_v[drive_t] * jump_t / 120
            return d >= new_pos.flat().dist(cpos.flat())
        return False

    def predict_ball(self, packet: superpacket, target_func, v, b):
        self_in_packet = basic_self_transfer(packet)
        car_location = self_in_packet.car_location
        team_side = self_in_packet.my_car.team * 2 - 1
        goal_pos = Vec3(0, -team_side * 5120, 0)
        #
        double_jump = self.get_double_jump()
        max_height = max_jump_height[double_jump] + 60 * bool(double_jump)
        # 
        accel_d, accel_v = get_acceleration(v, b)
        accel_d_boostless, accel_v_boostless = get_acceleration_boostless(v)
        accel_d_general = [accel_d_boostless, accel_d]
        accel_v_general = [accel_v_boostless, accel_v]
        # 
        for i1 in range(5, 720, 6):
            tick_nr = i1 + 1
            bpos = Vec3(packet.ball_info.ball_states[i1].physics.location)
            bvel = Vec3(packet.ball_info.ball_states[i1].physics.velocity)
            cond = self.jump_prediction_condition(car_location, bpos, bvel, target_func, accel_d, accel_v, tick_nr, double_jump, max_height, goal_pos)
            if cond == True:
                for i2 in range(i1 - 5, i1 + 1):
                    tick_nr = i2 + 1
                    bpos = Vec3(packet.ball_info.ball_states[i2].physics.location)
                    bvel = Vec3(packet.ball_info.ball_states[i2].physics.velocity)
                    cond = self.jump_prediction_condition(car_location, bpos, bvel, target_func, accel_d, accel_v, tick_nr, double_jump, max_height, goal_pos)
                    if cond == True:
                        bpos2 = Vec3(packet.ball_info.ball_states[i2 - 1].physics.location)
                        bvel2 = Vec3(packet.ball_info.ball_states[i2 - 1].physics.velocity)
                        c2 = self.jump_prediction_eligible(car_location, bpos2, bvel2, target_func, accel_d, accel_v, tick_nr - 1, double_jump, max_height, goal_pos)
                        return tick_nr, c2
        return tick_nr, False

    def recovery(self, packet, self_in_packet: basic_self_transfer):
        packet.controller.set_roll(-self_in_packet.car_rotation.roll)

    def drive_to_point_in_air(self, packet: superpacket, self_in_packet: basic_self_transfer, tick_nr, full_speed, bpos, bvel):
        team_side = self_in_packet.my_car.team * 2 - 1
        goal_pos = Vec3(0, -team_side * 5120, 0)
        new_bpos = self.used_func(bpos, bvel, goal_pos)
        packet.abstract_info.render.add_point(new_bpos, 0.01, 0.01, packet.abstract_info.render.renderer.white)
        on_ground = str(packet.car_info.players[packet.car_info.index].air_state) == "AirState.OnGround"
        jt, ja = jump_time(new_bpos.z - 17, self.get_double_jump())
        jump_t = round(jt * 120)
        #
        self.recovery(packet, self_in_packet)
        # Driving
        if on_ground:
            decelerate = self_in_packet.car_velocity.flat().length() * tick_nr / 120 >= (new_bpos - self_in_packet.car_location).flat().length() and full_speed == False
            packet.controller.basic_drive_to(self_in_packet, new_bpos, 1 - 2 * bool(decelerate), not decelerate)
        # Jumping
        if self_in_packet.car_velocity.flat().length() * jump_t / 120 >= (new_bpos - self_in_packet.car_location).flat().length() or on_ground == False:
            single_jumping = str(packet.car_info.players[packet.car_info.index].air_state) == "AirState.Jumping"
            packet.controller.set_jump_safe(on_ground or single_jumping or self_in_packet.my_car.last_input.jump == False and self.get_double_jump(), self_in_packet.my_car)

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
        tick_nr, full_speed = self.predict_ball(packet, self.used_func, self_in_packet.car_velocity.flat().length(), self_in_packet.boost)
        bpos = Vec3(packet.ball_info.ball_states[tick_nr - 1].physics.location)
        bvel = Vec3(packet.ball_info.ball_states[tick_nr - 1].physics.velocity)
        self.drive_to_point_in_air(packet, self_in_packet, tick_nr, full_speed, bpos, bvel)
        self.flip_into_ball(packet, self_in_packet)