from scummy_util.moremath import *
def yaw_conversion(p1, p2):
    '''
    Convert the yaw to remove the reference point.
    '''
    if abs(p1 - p2) > math.pi:
        return p2 - p1 + math.pi * 2 * sign(p1 - p2)
    else:
        return p2 - p1
def roll_conversion(p1, p2):
    '''
    Convert the roll to remove the reference point.
    '''
    if abs(p1 - p2) > math.pi / 2:
        return p2 - p1 + math.pi * sign(p1 - p2)
    else:
        return p2 - p1

def turn_radius(v):
    if v == 0:
        return 0
    else:
        return 1 * safe_div(curvature(v))
    
def curvature(v):
    if 0 <= v < 500:
        return 0.0069 - 5.84e-6 * v
    elif v < 1000:
        return 0.00561 - 3.26e-6 * v
    elif v < 1500:
        return 0.0043 - 1.95e-6 * v
    elif v < 1750:
        return 0.003025 - 1.1e-6 * v
    elif v < 2500:
        return 0.0018 - 4e-7 * v
    return 0

def newJumpTimeWall(h, double = 0):
    '''
    Get how long it takes to jump to a certain distance from a wall.
    '''
    single_time = -(-h - 7) / 538.9887109375
    if single_time >= 24 / 120:
        if single_time >= 25 / 120 and double > 0:
            if double == 1:
                return -(-h - 407 / 6) / 830.9887109375, 3
            else:
                return -(-h - 667 / 6) / 1038.9887109375, 2
        else:
            return single_time, 1
    else:
        s_eq = solve_quadratic(717.3359375, 272.7626953125, 17.671875, h, 1)
        if s_eq == None:
            return 0, 1
        else:
            return s_eq, 1

def newMaxJumpHeight(double):
    '''
    Get the highest possible jump from the ground.
    '''
    x = -(564.9931640625 + 292 * bool(double)) / (-325.0556640625 * 2)
    return -325.0556640625 * x**2 + (564.9931640625 + 292 * bool(double)) * x + -11.6591796875 - 292 * 25 / 120 * bool(double)

max_jump_height = [newMaxJumpHeight(False), newMaxJumpHeight(True)]
jumpThreshhold1 = -325.0556640625 * 0.2**2 + 564.9931640625 * 0.2 - 11.6591796875 
jumpThreshhold2 = -325.0556640625 * (25 / 120)**2 + 564.9931640625 * 25 / 120 - 11.6591796875 

def newJumpTime(h, double):
    '''
    Get the time it takes to jump to a certain height from the ground.
    '''
    if h >= jumpThreshhold1:
        if h >= jumpThreshhold2 and double:
            return solve_quadratic(-325.0556640625, 856.9931640625, -11.6591796875 - 292 * 25 / 120, min(h, max_jump_height[1]), -1), 2
        else:
            return solve_quadratic(-325.0556640625, 564.9931640625, -11.6591796875, min(h, max_jump_height[0]), -1), 1
    else:
        return solve_quadratic(392.2802734375, 272.7626953125, 17.671875, h, 1), 1# Get the controls (Intended point direction(Vec3), Current point direction(Vec3))

def offset_out_of_cube(offset, dir, length, width, height):
    forward_dir = dir.forward
    right_dir = dir.right
    up_dir = dir.up

    offset_forward = offset.dot(forward_dir)
    offset_right = offset.dot(right_dir)
    offset_up = offset.dot(up_dir)
    offset -= forward_dir * clamp(offset_forward, -length, length)
    offset -= right_dir * clamp(offset_right, -width, width)
    offset -= up_dir * clamp(offset_up, -height, height)
    return offset

def air_pos(pos, vel, t):
    return pos + vel * t + Vec3(0, 0, -325) * t**2

def air_pos_flip(pos, vel, t, remainder):
    time_during_flip = min(remainder, 0.65)
    time_before_flip = remainder - 0.65
    time_remaining = t
    new_pos = pos
    new_vel = vel
    if time_before_flip > 0:
        time_used = min(time_remaining, time_before_flip)
        new_pos = air_pos(new_pos, new_vel, time_used)
        new_vel = new_vel + Vec3(0, 0, -650) * time_used
        time_remaining = max(time_remaining - time_before_flip, 0)
    if time_remaining == 0:
        return new_pos, new_vel
    if time_during_flip > 0:
        time_used = min(time_remaining, time_during_flip)
        new_vel = new_vel.flat() * safe_div(new_vel.flat().length()) * min(new_vel.flat().length() + 500, 2300)
        new_pos = new_pos + new_vel * time_used
        time_remaining = max(time_remaining - time_during_flip, 0)
    if time_remaining == 0:
        return new_pos, new_vel
    return air_pos(new_pos, new_vel, time_remaining)

def landing_pos_flip_simple(pos, vel):
    return pos.flat() + vel.flat() * 0.1 + vel.flat() * safe_div(vel.flat().length()) * min(vel.flat().length() + 500, 2300) * 1.4

def distance_travelled_function_early(x, target_v):
    return target_v * (x + 35 / 36 * math.e**(-x * 36 / 35))

def distance_travelled_function_early_subtraction(x1, x2, target_v):
    return target_v * (x1 - x2 + 35 / 36 * (math.e**(-x1 * 36 / 35) - math.e**(-x2 * 36 / 35)))

def distance_travelled_function_middle(x, target_v):
    return target_v * (x + 1 / 16 * math.e**(-16 * x))

def distance_travelled_function_middle_subtraction(x1, x2, target_v):
    return target_v * (x1 - x2 + 1 / 16 * (math.e**(-16 * x1) - math.e**(-16 * x2)))

def distance_travelled_function_boostless(t, d = 0, v = 0):
    '''
    Distance travelled assuming no boost.
    '''
    new_d = d
    new_v = v
    time_remaining = t
    if new_v < 1400:
        target_v = 14000 / 9
        transition_t = -math.log(0.1, math.e) * 35 / 36
        reference_t = -math.log((target_v - new_v) / target_v, math.e) * 35 / 36
        used_t = transition_t - reference_t
        if time_remaining >= used_t:
            new_v = 1400
            new_d += distance_travelled_function_early_subtraction(transition_t, reference_t, target_v)
            time_remaining -= used_t
        else:
            new_v = target_v - (target_v - new_v) * math.e**(-time_remaining * 36 / 35)
            new_d += distance_travelled_function_early_subtraction(reference_t + time_remaining, reference_t, target_v)
            return new_d, new_v
    if new_v < 1410:
        target_v = 1410
        reference_t = -math.log((target_v - new_v) / target_v, math.e) / 16
        new_d += distance_travelled_function_middle_subtraction(reference_t + time_remaining, reference_t, target_v)
        new_v = 1410 - (1410 - new_v) * math.e**(-16 * time_remaining)
    else:
        new_d += new_v * time_remaining
    return new_d, new_v

def distance_travelled_function_unlimited_boost(t, d = 0, v = 0):
    '''
    Distance travelled assuming unlimited boost.
    '''
    new_d = d
    new_v = v
    time_remaining = t
    if new_v < 1400:
        target_v = 272125 / 108
        transition_t = -math.log(1 - 864 / 1555, math.e) * 35 / 36
        reference_t = -math.log((target_v - new_v) / target_v, math.e) * 35 / 36
        used_t = transition_t - reference_t
        if time_remaining >= used_t:
            new_v = 1400
            new_d += distance_travelled_function_early_subtraction(transition_t, reference_t, target_v)
            time_remaining -= used_t
        else:
            new_v = target_v - (target_v - new_v) * math.e**(-time_remaining * 36 / 35)
            new_d += distance_travelled_function_early_subtraction(reference_t + time_remaining, reference_t, target_v)
            return new_d, new_v
    if new_v < 1410:
        target_v = 1410 + 2975 / 48
        transition_t = -math.log(1 - 1410 / target_v, math.e) / 16
        reference_t = -math.log(1 - new_v / target_v, math.e) / 16
        used_t = transition_t - reference_t
        if time_remaining >= used_t:
            new_v = 1410
            new_d += distance_travelled_function_middle_subtraction(transition_t, reference_t, target_v)
            time_remaining -= used_t
        else:
            new_v = target_v - (target_v - new_v) * math.e**(-time_remaining * 16)
            new_d += distance_travelled_function_middle_subtraction(reference_t + time_remaining, reference_t, target_v)
            return new_d, new_v
        new_v = 1410 - (1410 - new_v) * math.e**(-16 * time_remaining)
    if new_v < 2300:
        time_to_full_speed = (2300 - new_v) / 2975 * 3
        if time_remaining >= time_to_full_speed:
            new_d += new_v * time_to_full_speed + 2975 / 6 * time_to_full_speed**2
            new_v = 2300
            time_remaining -= time_to_full_speed
        else:
            new_d += new_v * time_remaining + 2975 / 6 * time_remaining**2
            new_v += 2975 / 3 * time_remaining
            return new_d, new_v
    if new_v == 2300:
        new_d += new_v * time_remaining
        return new_d, new_v

def distance_travelled_function_limited_boost(t, b = 0, d = 0, v = 0):
    '''
    Distance travelled assuming a limited amount of boost.
    '''
    boost_t = b / 100 * 3
    new_d = d
    new_v = v
    if boost_t > 0:
        new_d, new_v = distance_travelled_function_unlimited_boost(min(t, boost_t), d, v)
    if t > boost_t:
        new_d, new_v = distance_travelled_function_boostless(max(boost_t - t, 0), d, v)
    return new_d, new_v