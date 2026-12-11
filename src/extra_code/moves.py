from util.vec import Vec3
from util.orientation import Orientation
from util.drive import steer_toward_target

from extra_code.ballread import *
from extra_code.carread import *
from scummy_util.moremath import *

import math

class ball_read_team():
    def __init__(self):
        self

    def get_horizontal_lines(self, superpacket):
        '''
        Get points where the direction of the ball changes.
        '''
        dir_changes = [0]
        lines = []
        og_bvel = Vec3(superpacket.ball_states[0].physics.velocity).flat()
        og_bvel_normal = og_bvel * safe_div(og_bvel.length())
        og_bpos = Vec3(superpacket.ball_states[0].physics.location).flat()
        for i in range(1, len(superpacket.ball_states)):
            bpos = Vec3(superpacket.ball_states[i].physics.location).flat()
            if abs((bpos - og_bpos).dot(Vec3(og_bvel_normal.y, -og_bvel_normal.x, 0))) > 50:
                bvel = Vec3(superpacket.ball_states[i].physics.velocity).flat()
                lines.append([og_bpos, og_bpos + og_bvel_normal * (bpos - og_bpos).dot(og_bvel_normal)])
                og_bpos = bpos
                og_bvel_normal = og_bvel * safe_div(og_bvel.length())
                og_bvel = bvel
        bpos = Vec3(superpacket.ball_states[-1].physics.location).flat()
        lines.append([og_bpos, og_bpos + og_bvel_normal * (bpos - og_bpos).dot(og_bvel_normal)])
        return lines
        '''
            if safe_angle(bvel, og_bvel) > math.asin(1 / 600):
                og_bvel = bvel
                dir_changes.append(i)
        '''

    def line_intersection_in_order(self, line_list, shapes):
        shape_nr = 0
        shape_count = len(shapes)
        current_shape = shapes[shape_nr]
        in_order = True
        prev_r = 0
        i = 0
        for line in line_list:
            r = self.line_intersection(line, current_shape)
            while r >= 0:
                if i + r < prev_r:
                    # If the intersection takes place before the previous one
                    in_order = False
                    break
                else:
                    # Move on to the next shape
                    shape_nr += 1
                    if shape_nr < shape_count:
                        current_shape = shapes[shape_nr]
                    else:
                        break
            if in_order == False or shape_nr == shape_count:
                break
            i += 1
        if shape_nr < shape_count:
            in_order = False
        return in_order

    def line_intersection(self, l1, l2):
        l1_offset = l1[1] - l1[0]
        l2_offset = l2[1] - l2[0]
        l1_right = Vec3(l1_offset.y, -l1_offset.x, 0) * safe_div(l1_offset.length())
        l2_right = Vec3(l2_offset.y, -l2_offset.x, 0) * safe_div(l2_offset.length())
        side2010 = (l2[0] - l1[0]).dot(l1_right)
        side2110 = (l2[1] - l1[0]).dot(l1_right)
        side1020 = (l1[0] - l2[0]).dot(l2_right)
        side1120 = (l1[1] - l2[0]).dot(l2_right)
        if side2010 * side2110 <= 0 and side1020 * side1120 <= 0:
            return abs(side1020) * safe_div(abs(side1020 - side1120))
        return -1

    def any_line_intersection(self, line_list, target_l):
        i = 0
        for line in line_list:
            r = self.line_intersection(line, target_l)
            if r >= 0:
                return [i, r]
            i += 1
        return [-1, -1]

    def line_intersection_circle(self, l, p, r):
        l_offset = l[1] - l[0]
        l_length = l_offset.length()
        l_forward = l_offset * safe_div(l_length)
        l_right = Vec3(l_offset.y, -l_offset.x, 0) * safe_div(l_length)
        cp = p - l[0]
        h_offset = abs(cp.dot(l_right))
        v_offset = cp.dot(l_forward)
        if v_offset > 0:
            v_offset = max(v_offset - l_length, 0)
        return math.sqrt(v_offset**2 + h_offset**2) <= r

    def any_line_intersection_circle(self, line_list, p, r):
        for line in line_list:
            if self.line_intersection_circle(line, p, r) == True:
                return True
        return False

class move():
    def __init__(self):
        self.done = False

    def set_done(self, state):
        self.done = state

class ShootBall(move):
    def __init__(self, targetPos, hit_offset = Vec3(0, 0, 0), shotType = "Single Jump", allow_backwards = False):
        super().__init__()
        self.targetPos = targetPos
        self.shotType = shotType
        self.predictionsUsed = {
            "Single Jump": {
                "Full": single_jump_prediction,
                "Height": single_jump_prediction_height,
            },
            "Goalie": {
                "Full": goalie_prediction,
                "Height": double_jump_prediction_height,
            },
            "Double Jump": {
                "Full": double_jump_prediction,
                "Height": double_jump_prediction_height,
            },
            "Flick": {
                "Full": single_jump_prediction,
                "Height": single_jump_prediction_height,
            },
            "Aerial": {
                "Full": single_jump_prediction,
                "Height": single_jump_prediction_height,
            },
            "Chip": {
                "Full": single_jump_prediction,
                "Height": single_jump_prediction_height,
            },
            "Musty": {
                "Full": single_jump_prediction,
                "Height": single_jump_prediction_height,
            },
            "Fifty": {
                "Full": single_jump_prediction,
                "Height": single_jump_prediction_height,
            },
            "Jump Redirect": {
                "Full": single_jump_prediction,
                "Height": single_jump_prediction_height,
            },
        }
        self.boost_preserved = 0
        self.jumping = False
        self.prev_hit = None
        self.allow_backwards = allow_backwards
        self.hit_offset = hit_offset
        self.calculated_hit_frame = 0

    def run(self, superpacket, index):
        allow_backwards = self.allow_backwards
        my_car = superpacket.players[index]
        if self.prev_hit == None:
            self.prev_hit = my_car.latest_touch
        double_jump = self.shotType == "Double Jump"
        boost_allowed = max(my_car.boost - self.boost_preserved, 0)

        superpacket.controller.reset()
        car_location = Vec3(my_car.physics.location)
        car_velocity = Vec3(my_car.physics.velocity)
        car_orientation = Orientation(my_car.physics.rotation)

        used_tick_nr_boostless = readBallSub(superpacket.ball_states, 6, 2, self.predictionsUsed[self.shotType]["Full"], [car_location + self.hit_offset, superpacket.extra_values.travel_d[0], superpacket.extra_values.travel_v[0]])
        used_tick_nr_boosted = readBallSub(superpacket.ball_states, 6, 2, self.predictionsUsed[self.shotType]["Full"], [car_location + self.hit_offset, superpacket.extra_values.travel_d[1], superpacket.extra_values.travel_v[1]])
        used_tick_nrs = [used_tick_nr_boostless, used_tick_nr_boosted]
        jt_boostless, ja_boostless = newJumpTime(superpacket.ball_states[used_tick_nrs[0] - 1].physics.location.z - 17, double_jump)
        jt_boosted, ja_boosted = newJumpTime(superpacket.ball_states[used_tick_nrs[1] - 1].physics.location.z - 17, double_jump)
        jts = [jt_boostless, jt_boosted]

        jump_ticks = [round(jts[0] * 60) * 2, round(jts[1] * 60) * 2]
        drive_ticks = [max(used_tick_nrs[0] - jump_ticks[0], 0), max(used_tick_nrs[1] - jump_ticks[1], 0)]
        target_ball_boostless = Vec3(superpacket.ball_states[used_tick_nrs[0] - 1].physics.location) - self.hit_offset
        target_ball_boost = Vec3(superpacket.ball_states[used_tick_nrs[1] - 1].physics.location) - self.hit_offset
        target_balls = [target_ball_boostless, target_ball_boost]
        dir_to_use = bool((target_balls[1] - car_location).dot(car_orientation.forward) > 0 and boost_allowed > 0)

        used_tick_nr = used_tick_nrs[dir_to_use]
        jump_tick = jump_ticks[dir_to_use]
        target_ball = target_balls[dir_to_use]
        safe_jumping = False

        if double_jump == True and str(my_car.air_state) == "AirState.InAir":
            v = superpacket.controller.set_jump_safe(not my_car.last_input.jump, my_car)
            if v == True:
                safe_jumping = True
        else:
            superpacket.controller.set_jump((superpacket.extra_values.travel_v[1][0] * jump_tick / 120 >= (target_ball - car_location).flat().length() or str(my_car.air_state) != "AirState.OnGround") and self.shotType != "Chip")
        if str(my_car.air_state) == "AirState.OnGround":
            expected_dir = 1 - 2 * bool((target_ball - car_location).dot(car_orientation.forward) < 0 and allow_backwards == True)
            superpacket.controller.set_steer(steer_toward_target(my_car, target_ball, backwards = expected_dir == -1))
            stopper = car_velocity.flat().length() * used_tick_nr / 120 > (car_location - target_ball).flat().length() and not self.predictionsUsed[self.shotType]["Height"](superpacket.ball_states[used_tick_nr - 3])
            superpacket.controller.set_throttle(expected_dir * (1 - 2 * bool(car_velocity.dot(car_orientation.forward) * expected_dir > 0 and stopper)))
            superpacket.controller.set_boost(superpacket.controller.controls.throttle == 1 and expected_dir == 1 and boost_allowed > 0)
            self.calculated_hit_frame = superpacket.match_info.frame_num + used_tick_nr
        if str(my_car.air_state) == "AirState.InAir" and safe_jumping == False:
            if double_jump == True and my_car.has_double_jumped == True and car_velocity.z >= 0:
                up_excess = target_ball.z - max_jump_height[0] - 17
                up_angle = math.asin(max(min(up_excess / 60, 1), 0))
                target_point = car_velocity.flat().rescale(math.cos(up_angle)) + Vec3(0, 0, math.sin(up_angle))
                superpacket.controller.controls.pitch, superpacket.controller.controls.yaw = point_toward(Vec3(0, 0, 1), car_orientation.forward, my_car.physics.rotation, superpacket.saved_values.rot_vel)
                roll_dev = math.atan2((target_ball - car_location).dot(car_orientation.right), (target_ball - car_location).dot(car_orientation.up))
                superpacket.controller.set_roll(sign(roll_dev - superpacket.saved_values.rot_vel[2] * abs(superpacket.saved_values.rot_vel[2]) / 76.68))
            else:
                superpacket.controller.controls.pitch, superpacket.controller.controls.yaw = point_toward((target_ball - car_location).flat(), car_orientation.forward, my_car.physics.rotation, superpacket.saved_values.rot_vel)
                roll_dev = math.atan2(Vec3(0, 0, 1).dot(car_orientation.right), Vec3(0, 0, 1).dot(car_orientation.up))
                superpacket.controller.set_roll(sign(roll_dev - superpacket.saved_values.rot_vel[2] * abs(superpacket.saved_values.rot_vel[2]) / 76.68))
        
        # Render
        superpacket.render.add_point(target_ball.flat(), 0.01, 0.01, superpacket.render.renderer.red)
        superpacket.render.add_point(car_location.flat() + car_velocity.flat() / 120 * used_tick_nr, 0.01, 0.01, superpacket.render.renderer.green)
        superpacket.render.add_point_2d((superpacket.extra_values.travel_v[1][0] * jump_tick / 120) / 10000, 0.1, 0.005, 0.1, superpacket.render.renderer.green)
        superpacket.render.add_point_2d((target_ball - car_location).flat().length() / 10000, 0.1, 0.005, 0.1, superpacket.render.renderer.red)
        # Hitbox
        for x in range(-1, 3, 2):
            for y in range(-1, 3, 2):
                superpacket.render.add_line(car_location + car_orientation.forward * (my_car.hitbox_offset.x + my_car.hitbox.length * x / 2) + car_orientation.right * (my_car.hitbox_offset.y + my_car.hitbox.width * y / 2) + car_orientation.up * (my_car.hitbox_offset.z + my_car.hitbox.height * 0.5), car_location + car_orientation.forward * (my_car.hitbox_offset.x + my_car.hitbox.length * x / 2) + car_orientation.right * (my_car.hitbox_offset.y + my_car.hitbox.width * y / 2) + car_orientation.up * (my_car.hitbox_offset.z - my_car.hitbox.height * 0.5), superpacket.render.renderer.white)
                # for z in range(-1, 3, 2):
                #     superpacket.render.add_point(car_location + car_orientation.forward * (my_car.hitbox_offset.x + my_car.hitbox.length * x / 2) + car_orientation.right * (my_car.hitbox_offset.y + my_car.hitbox.width * y / 2) + car_orientation.up * (my_car.hitbox_offset.z + my_car.hitbox.height * z / 2), 0.01, 0.01, superpacket.render.renderer.white)
        # Done
        if superpacket.match_info.frame_num >= self.calculated_hit_frame and str(my_car.air_state) != "AirState.OnGround":
            self.set_done(True)
        if my_car.latest_touch != self.prev_hit:
            self.prev_hit = my_car.latest_touch
            self.set_done(True)

def single_jump_prediction(bp, tick_nr, condition_vars):
    if bp.physics.location.z - 17 <= max_jump_height[0]:
        jt, ja = newJumpTime(bp.physics.location.z - 17, False)
        jump_tick = min(round(jt * 60) * 2, tick_nr)
        drive_tick = max(tick_nr - jump_tick, 0)
        if condition_vars[1][drive_tick] + condition_vars[2][drive_tick] * jump_tick / 120 >= (Vec3(bp.physics.location) - condition_vars[0]).flat().length():
            return True
        return False
    return False

def single_jump_prediction_height(bp):
    if bp.physics.location.z - 17 <= max_jump_height[0]:
        return True
    return False

def double_jump_prediction(bp, tick_nr, condition_vars):
    if bp.physics.location.z - 17 <= max_jump_height[1] + 60:
        jt, ja = newJumpTime(bp.physics.location.z - 17, True)
        jump_tick = min(round(jt * 60) * 2, tick_nr)
        drive_tick = max(tick_nr - jump_tick, 0)
        if condition_vars[1][drive_tick] + condition_vars[2][drive_tick] * jump_tick / 120 >= (Vec3(bp.physics.location) - condition_vars[0]).flat().length():
            return True
        return False
    return False

def goalie_prediction(bp, tick_nr, condition_vars):
    if bp.physics.location.z - 17 <= max_jump_height[1] + 60 and bp.physics.location.y * condition_vars[3] >= condition_vars[4]:
        jt, ja = newJumpTime(bp.physics.location.z - 17, True)
        jump_tick = min(round(jt * 60) * 2, tick_nr)
        drive_tick = max(tick_nr - jump_tick, 0)
        if condition_vars[1][drive_tick] + condition_vars[2][drive_tick] * jump_tick / 120 >= (Vec3(bp.physics.location) - condition_vars[0]).flat().length():
            return True
        return False
    return False

def double_jump_prediction_height(bp):
    if bp.physics.location.z - 17 <= max_jump_height[1] + 60:
        return True
    return False

def chip_prediction(bp, tick_nr, condition_vars):
    if bp.physics.location.z - 17 <= 92.75:
        jt, ja = newJumpTime(bp.physics.location.z - 17, False)
        jump_tick = min(round(jt * 60) * 2, tick_nr)
        drive_tick = max(tick_nr - jump_tick, 0)
        if condition_vars[1][drive_tick] + condition_vars[2][drive_tick] * jump_tick / 120 >= (Vec3(bp.physics.location) - condition_vars[0]).flat().length():
            return True
        return False
    return False

def chip_prediction_height(bp):
    if bp.physics.location.z - 17 <= 92.75:
        return True
    return False

class generic_drive_to(move):
    def __init__(self, tpos, backwards = False):
        super().__init__()
        self.tpos = tpos
        self.backwards = backwards
    
    def run(self, superpacket, index):
        superpacket.controller.reset()
        my_car = superpacket.players[index]
        car_location = Vec3(my_car.physics.location)
        car_velocity = Vec3(my_car.physics.velocity)
        car_angular_velocity = Vec3(my_car.physics.angular_velocity)
        car_orientation = Orientation(my_car.physics.rotation)

        turn_r = 12500 / 10

        car_forward = Vec3(car_orientation.forward.x, car_orientation.forward.y, 0)
        car_forward = car_forward * safe_div(car_forward.length())

        car_right = Vec3(car_orientation.forward.y, -car_orientation.forward.x, 0)
        car_right = car_right * safe_div(car_right.length())

        car_circle_right = car_location.flat() + car_right * turn_r
        car_circle_left = car_location.flat() - car_right * turn_r

        superpacket.controller.set_steer(steer_toward_target(my_car, self.tpos, 5, self.backwards))
        superpacket.controller.set_handbrake(car_angular_velocity.length() > min(car_velocity.length() / 1000, 1.5) and safe_angle(car_orientation.forward.flat(), car_velocity.flat()) < math.pi / 5 and (min(self.tpos.flat().dist(car_circle_left), self.tpos.flat().dist(car_circle_right)) < turn_r or car_orientation.forward.flat().dot((self.tpos - car_location).flat()) < 0))
        superpacket.controller.set_throttle(1 - 2 * bool(self.backwards))

class new_drive_to(move):
    def __init__(self, target_pos, look_dir = None, bidirectional = False, forward_preference = 1, boost_preserved = 100, flip_allowed = False, handbrake_allowed = False, walls_allowed = False, stop = False, scheduled_tick = None):
        '''
        Drives to a point on the field.

        * target_pos: the point to aim for (required)
        * look_dir: the intended direction to look at, default = None (doesn't care about looking)
        * bidirectional: whether to allow the look_dir to be faced backwards
        * forward_preference: 1 = forwards drive only, -1 = backwards drive only, 0 = the most efficient of forward/backward driving
        * boost_preserved: boost amount reserved for other purposes
        * flip_allowed: whether to flip for extra speed
        * handbrake_allowed: whether to use the handbrake for maneuvers
        * walls_allowed: whether to allow the car to drive up walls or to just stay on the ground
        * stop: whether to stop moving when the point has been reached
        * scheduled_tick: the tick at which the car should arrive, default = None (arrives as fast as it can)
        '''
        super().__init__()
        self.target_pos = target_pos
        self.look_dir = look_dir
        self.bidirectional = bidirectional
        self.forward_preference = forward_preference
        self.boost_preserved = boost_preserved
        self.flip_allowed = flip_allowed
        self.handbrake_allowed = handbrake_allowed
        self.walls_allowed = walls_allowed
        self.stop = stop
        self.scheduled_tick = scheduled_tick
        # Field
        diagonal_edge = 8064
        ground_points = [Vec3(5120 - 8064, 5120, 0), Vec3(8064 - 5120, 5120, 0), Vec3(4096, 8064 - 4096, 0), Vec3(4096, -(8064 - 4096), 0), Vec3(8064 - 5120, -5120, 0), Vec3(5120 - 8064, -5120, 0), Vec3(-4096, -(8064 - 4096), 0), Vec3(-4096, 8064 - 4096, 0)]
        self.ground_borders = []
        self.ground_border_dirs = []
        for i in range(8):
            self.ground_border_dirs.append(-Vec3(math.sin(math.pi / 4 * i), math.cos(math.pi / 4 * i), 0))
        self.wall_count = 0
        for i in range(8):
            self.wall_count += 1
            self.ground_borders.append([ground_points[i], ground_points[(i + 1) % 8], self.ground_border_dirs[i]])

    def turn_circles(self, pos, right, turn_r):
        '''
        Get the turn circles for a given position and specified radius.
        '''
        return [pos - right * turn_r, pos + right * turn_r]

    def circle_intersection_with_line(self, line, circle_pos, r):
        line_offset = line[1] - line[0]
        line_offset_normal = line_offset.normalized()
        line_length = line_offset.length()
        circle_pos_along_line = (circle_pos - line[0]).dot(line_offset_normal)
        circle_pos_along_line_bounded = clamp(circle_pos_along_line, 0, line_length)
        nearest_point_on_line = line[0] + line_offset_normal * circle_pos_along_line
        nearest_point_on_line_bounded = line[0] + line_offset_normal * circle_pos_along_line_bounded
        dist_from_line = circle_pos.dist(nearest_point_on_line)
        li = []
        if dist_from_line <= r:
            edge_offset_from_center = math.sqrt(r**2 - dist_from_line**2)
            if 0 <= circle_pos_along_line - edge_offset_from_center <= line_length:
                li.append(line[0] + line_offset_normal * (circle_pos_along_line - edge_offset_from_center))
            if 0 <= circle_pos_along_line + edge_offset_from_center <= line_length:
                li.append(line[0] + line_offset_normal * (circle_pos_along_line + edge_offset_from_center))
        return li

    def first_intersection_by_angle(self, intersections, circle_pos, angle_dir, mid):
        first_angle = math.pi * 2
        for i in intersections:
            a = self.get_angle_to_steer(circle_pos, i, mid, angle_dir)
            first_angle = min(first_angle, a)
        return first_angle
    
    def point_from_circle_edge(self, circle_pos, r, p, dir):
        original_offset = circle_pos - p
        tangent = math.sqrt(r**2 / (original_offset.length()**2 - r**2))
        tangent_angle = math.atan(tangent)
        new_offset = original_offset * math.cos(tangent_angle) + Vec3(original_offset.y, -original_offset.x) * math.sin(tangent_angle) * dir
        new_offset_normal = new_offset.normalized()
        nearest_point_to_circle = original_offset.dot(new_offset_normal)
        pos = p + new_offset_normal * nearest_point_to_circle
        return pos

    def get_angle_on_circle(self, circle_pos, p):
        offset = p - circle_pos
        a1 = math.atan2(offset.y, offset.x)
        return a1

    def get_angle_to_steer(self, circle_pos, p, mid, direction):
        a_ref = self.get_angle_on_circle(circle_pos, mid)
        a_other = self.get_angle_on_circle(circle_pos, p)
        angle_offset = a_other - a_ref
        if angle_offset * direction < 0:
            angle_offset += direction * math.pi * 2
        return abs(angle_offset)

    def run(self, superpacket, index):
        for i in self.ground_borders:
            superpacket.render.add_line(i[0] + Vec3(0, 0, 20), i[1] + Vec3(0, 0, 20), superpacket.render.renderer.blue)
        # Car variables
        superpacket.controller.reset()
        my_car = superpacket.players[1 - index]
        car_location = Vec3(my_car.physics.location)
        car_velocity = Vec3(my_car.physics.velocity)
        car_angular_velocity = Vec3(my_car.physics.angular_velocity)
        car_rotation = my_car.physics.rotation
        car_orientation = Orientation(car_rotation)
        if self.scheduled_tick == None:
            frames_remaining = 0
        else:
            frames_remaining = max(self.scheduled_tick - superpacket.match_info.frame_num, 0)
        # Turning variables
        turn_r = 12500 / 10
        surface_car_forward = Vec3(math.cos(car_rotation.yaw), math.sin(car_rotation.yaw), 0)
        surface_car_right = Vec3(math.sin(car_rotation.yaw), -math.cos(car_rotation.yaw), 0)
        surface_car_up = Vec3(0, 0, 1)
        turn_circles_car = self.turn_circles(car_location, surface_car_right, turn_r)
        # Intersections with boundaries
        boundary_intersections = [[], []]
        for i in range(2):
            for w in self.ground_borders:
                new_li = self.circle_intersection_with_line(w, turn_circles_car[i], turn_r)
                for n in new_li:
                    boundary_intersections[i].append(n)
        # First intersection by driving path
        for i in range(2):
            for n in boundary_intersections[i]:
                superpacket.render.add_point(n, 0.01, 0.01, superpacket.render.renderer.white)
        forward = True
        first_intersections = [self.first_intersection_by_angle(boundary_intersections[0], turn_circles_car[0], 1 * (2 * bool(forward) - 1), car_location), self.first_intersection_by_angle(boundary_intersections[1], turn_circles_car[1], -1 * (2 * bool(forward) - 1), car_location)]
        if self.look_dir != None:
            print("WIP")
        else:
            superpacket.render.add_point(self.target_pos, 0.01, 0.01, superpacket.render.renderer.cyan)
            valid_turns = [True, True]
            for i in range(2):
                straight_point = self.point_from_circle_edge(turn_circles_car[i], turn_r, self.target_pos, (2 * i - 1) * (2 * bool(forward) - 1))
                a = self.get_angle_to_steer(turn_circles_car[i], straight_point, car_location, (1 - 2 * i) * (2 * bool(forward) - 1))
                print(str(i) + ": " + str(a) + " > " + str(first_intersections[i]))
                col = superpacket.render.renderer.green
                if a > first_intersections[i]:
                    valid_turns[i] = False
                    col = superpacket.render.renderer.red
                superpacket.render.add_point(straight_point, 0.01, 0.01, col)
                superpacket.render.add_line(straight_point, self.target_pos, col)
                superpacket.render.add_point(turn_circles_car[i] + (surface_car_forward * math.sin(first_intersections[i]) + surface_car_right * math.cos(first_intersections[i]) * (1 - 2 * i)) * turn_r, 0.01, 0.01, superpacket.render.renderer.purple)
                superpacket.render.add_point(turn_circles_car[i] + (surface_car_forward * math.sin(a) + surface_car_right * math.cos(a) * (1 - 2 * i)) * turn_r, 0.01, 0.01, superpacket.render.renderer.yellow)

class drive_to(move):
    def __init__(self, pos, look_dir = None, boost_preserved = 0, flip_allowed = False, handbrake_allowed = 1, stop = False, scheduled_tick = 0):
        super().__init__()
        self.look_dir = look_dir
        if look_dir != None:
            self.look_dir = self.look_dir * safe_div(look_dir.length())
        self.boost_preserved = boost_preserved
        self.flip_allowed = flip_allowed
        self.handbrake_allowed = handbrake_allowed
        self.stop = stop
        self.tpos = pos
        self.scheduled_tick = scheduled_tick

    def run(self, superpacket, index):
        superpacket.controller.reset()
        my_car = superpacket.players[index]
        car_location = Vec3(my_car.physics.location)
        car_velocity = Vec3(my_car.physics.velocity)
        car_angular_velocity = Vec3(my_car.physics.angular_velocity)
        car_orientation = Orientation(my_car.physics.rotation)

        frames_remaining = max(self.scheduled_tick - superpacket.match_info.frame_num, 0)
        # 
        new_tpos = self.tpos
        turn_r_real = 12500 / 11
        turn_r = 12500 / 10

        car_forward = Vec3(car_orientation.forward.x, car_orientation.forward.y, 0)
        car_forward = car_forward * safe_div(car_forward.length())

        car_right = Vec3(car_orientation.forward.y, -car_orientation.forward.x, 0)
        car_right = car_right * safe_div(car_right.length())

        if self.look_dir != None:
            look_right = Vec3(self.look_dir.y, -self.look_dir.x, 0)

            target_circle_right = self.tpos + look_right * turn_r
            target_circle_left = self.tpos - look_right * turn_r

            car_offset_left = (car_location - target_circle_left).flat()
            car_offset_right = (car_location - target_circle_right).flat()

        car_circle_right = car_location.flat() + car_right * turn_r
        car_circle_left = car_location.flat() - car_right * turn_r

        if self.look_dir != None and min(car_offset_left.length(), car_offset_right.length()) >= turn_r_real:
            used_side = target_circle_left
            if car_offset_right.length() < car_offset_left.length():
                used_side = target_circle_right
            new_tpos = used_side + car_right * turn_r * (1 - 2 * bool(used_side == target_circle_right))
            if min(car_offset_left.length(), car_offset_right.length()) <= turn_r + 50 and (new_tpos - car_location).dot(car_forward) < 0:
                new_tpos = used_side + (car_location - used_side).flat().rescale(turn_r)
        superpacket.controller.set_steer(steer_toward_target(my_car, new_tpos))
        superpacket.controller.set_handbrake(self.handbrake_allowed >= 1 and car_angular_velocity.length() > min(car_velocity.length() / 1000, 1.5) and safe_angle(car_orientation.forward.flat(), car_velocity.flat()) < math.pi / 5 and (min(new_tpos.flat().dist(car_circle_left), new_tpos.flat().dist(car_circle_right)) < turn_r or car_orientation.forward.flat().dot((new_tpos - car_location).flat()) < 0))
        # 
        if self.stop == True:
            if (car_location - self.tpos).flat().length() < 50 and car_velocity.length() < 50:
                superpacket.controller.set_throttle(0) # Stop when in a good position to avoid screwing itself
                if superpacket.controller.controls.throttle == -1:
                    superpacket.controller.set_handbrake(False)
            else:
                superpacket.controller.set_throttle(sign((car_location - self.tpos).flat().length() - 50 - car_velocity.dot(car_orientation.forward) * abs(car_velocity.dot(car_orientation.forward)) / 6000))
                if superpacket.controller.controls.throttle == -1:
                    superpacket.controller.set_handbrake(False)
        else:
            superpacket.controller.set_throttle(1)
        if my_car.boost > self.boost_preserved:
            superpacket.controller.set_boost(str(my_car.air_state) == "AirState.OnGround" and car_velocity.dot(car_orientation.forward) >= 0 and superpacket.controller.controls.throttle == 1 and safe_angle(car_orientation.forward, (new_tpos - car_location).flat()) < math.pi / 2 and (car_location - new_tpos).flat().length() > 50 - 2300**2 / 6000)
        elif self.flip_allowed >= 1 and str(my_car.air_state) == "AirState.OnGround" and abs(superpacket.controller.controls.steer) <= 0.1 and (new_tpos - car_location).length() >= landing_pos_flip_simple(car_location, car_velocity).flat().dist(car_location.flat()) + min(car_velocity.flat().length() + 500, 2300)**2 / 6000 and car_velocity.flat().length() >= 800:
            superpacket.controller.begin_front_flip(superpacket.og_packet)
        if self.look_dir != None:
            superpacket.render.add_line(self.tpos + Vec3(0, 0, 20), self.tpos + self.look_dir * 1000 + Vec3(0, 0, 20), superpacket.render.renderer.yellow)
            superpacket.render.add_line(car_location, car_offset_left + Vec3(0, 0, 20), superpacket.render.renderer.red)
            superpacket.render.add_line(car_location, car_offset_right + Vec3(0, 0, 20), superpacket.render.renderer.green)
        superpacket.render.add_line(car_location, new_tpos, superpacket.render.renderer.white)
        superpacket.render.add_point(new_tpos, 0.01, 0.01, superpacket.render.renderer.blue)
        # Done
        if (car_location - self.tpos).flat().length() <= 50:
            self.set_done(True)
        ''' Half Flip Test
        if my_car.has_jumped == False:
            new_tpos = (car_location - car_orientation.forward * 1000).flat()
        if my_car.has_dodged == False:
            superpacket.controller.set_jump(not my_car.last_input.jump)
            superpacket.controller.set_pitch(1)
            superpacket.controller.set_yaw(0)
            superpacket.controller.set_roll(0)
        else:
            superpacket.controller.controls.pitch, superpacket.controller.controls.yaw = point_toward((new_tpos - car_location).flat(), car_orientation.forward, my_car.physics.rotation, superpacket.saved_values.rot_vel)
            if safe_angle(car_orientation.forward, (new_tpos - car_location).flat()) > math.pi / 2:
                superpacket.controller.set_roll(sign(my_car.physics.rotation.roll, 1))
            else:
                superpacket.controller.set_roll(-sign(my_car.physics.rotation.roll, 1))
        '''

class boost_pads():
    def __init__(self, superpacket):
        self.small_pads = []
        self.big_pads = []
        for i in range(len(superpacket.boost_pads)):
            pad = refactored_pad(superpacket.boost_pads[i], superpacket.boost_pads_packet[i])
            if superpacket.boost_pads[i].is_full_boost == True:
                self.big_pads.append(pad)
            else:
                self.small_pads.append(pad)

    def nearest_big_pad(self, pos, target):
        min_score = math.inf
        best_pad = None
        for pad in self.big_pads:
            d1 = pos.dist(Vec3(pad.location))
            if pad.is_active == True or pad.timer <= d1 / 2300:
                score = d1 + target.dist(Vec3(pad.location))
                if score < min_score:
                    min_score = score
                    best_pad = pad
        return best_pad

class refactored_pad():
    def __init__(self, field_info, packet):
        self.is_full_boost = field_info.is_full_boost
        self.location = field_info.location
        self.is_active = packet.is_active
        self.timer = packet.timer