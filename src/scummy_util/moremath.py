import math
from util.vec import Vec3
# Flattens a vector in a specific direction
def flatten_vector(v, dir):
    return v - dir * v.dot(dir)
# Return a value with limitations
def clamp(x, m, M):
    '''
    Limit a value to be between two values.
    '''
    if x < m:
        return m
    elif x > M:
        return M
    return x
# Divide numbers without division by 0
def safe_div(x):
    '''
    Get the operation 1 / x without throwing an error.
    '''
    if x == 0:
        return math.inf
    return 1 / x

def sign(v, pref = 0):
    '''
    Get the sign of a number with a preference if v == 0.
    '''
    if v != 0:
        return bool(v > 0) - bool(v < 0)
    else:
        return bool(pref > 0) - bool(pref < 0)

def safe_angle(a1, a2):
    try:
        return a1.ang_to(a2)
    except:
        return 0

def solve_quadratic(a, b, c, ans, side):
    '''
    Solve a quadratic equation ax^2 + bx + c = ans
    '''
    rt = (ans - c) / a + b**2 / (4 * a**2)
    if rt < 0:
        return None
    else:
        return -b / (2 * a) + math.sqrt(rt) * sign(side)# Direction of position (position(Vec3))
def dir_convert(pos):
    '''
    Normalize the vector without throwing an error.
    '''
    if pos.length() > 0:
        return pos.normalized()
    else:
        return Vec3(0, 0, 0)
def get_aerial_control(dir, orig):
    '''
    Get the angle to turn to face a certain direction.
    '''
    # The problem
    ref_pitch = orig.pitch
    target_pitch = math.asin(dir.z)
    target_yaw = math.acos(dir.x * safe_div(Vec3(dir.x, dir.y, 0).length())) * sign(dir.y)
    offset_yaw = target_yaw - orig.yaw
    # Extra variables
    dist = math.sqrt((math.cos(ref_pitch) - math.cos(target_pitch) * math.cos(offset_yaw))**2 + (math.cos(target_pitch) * math.sin(offset_yaw))**2 + (math.sin(ref_pitch) - math.sin(target_pitch))**2)
    travel_angle = math.asin(dist / 2) * 2
    # Breakdown
    aa = math.cos(ref_pitch) * math.cos(travel_angle)
    ab = math.sin(ref_pitch) * math.sin(travel_angle)
    ac = math.cos(target_pitch) * math.cos(offset_yaw)
    ar_1 = (aa - ac) * safe_div(ab)

    ad = math.sin(travel_angle)
    ae = math.cos(target_pitch) * math.sin(offset_yaw)
    ar_2 = ae * safe_div(ad)

    af = math.sin(ref_pitch) * math.cos(target_pitch)
    ag = math.cos(ref_pitch) * math.sin(travel_angle)
    ah = math.sin(target_pitch)
    ar_3 = -(af - ah) * safe_div(ag)
    # Solution
    if abs(ar_1) <= 1:
        found_angle = math.acos(ar_1)
    elif abs(ar_3) <= 1:
        found_angle = math.acos(ar_3)
    else:
        found_angle = 0
        if False:
            print("B: " + str(travel_angle) + ", Ref(p): " + str(ref_pitch) + ", Target(p): " + str(target_pitch) + ", Offset(y): " + str(offset_yaw))
    return found_angle * sign(abs(ad * math.sin(found_angle) - ae) - abs(ad * math.sin(-found_angle) - ae))

def aerial_control(front, orig_dir, orig_rot, k):
    '''
    Get the controls to accelerate the turn to face a specific point.
    '''
    to_attack = get_aerial_control(dir_convert(front), orig_rot)
    # Roll
    '''
    controls.roll = 1
    '''
    # Controls
    p_c = math.cos(to_attack)
    p_y = -math.sin(to_attack)
    # Pitch & Yaw
    return (p_c * math.cos(orig_rot.roll) + p_y * math.sin(orig_rot.roll)) * clamp(safe_angle(front, orig_dir) * k, -1, 1), (p_y * math.cos(orig_rot.roll) - p_c * math.sin(orig_rot.roll)) * clamp(safe_angle(front, orig_dir) * k, -1, 1)

def point_toward(aerial_front, car_direction, car_rotation, rot_vel):
    '''
    Point the car in a certain direction.
    '''
    vd_pitch, vd_yaw = aerial_control(aerial_front, car_direction, car_rotation, 1)
    c_pitch = vd_pitch - math.sqrt(abs(rot_vel[0]) / 6.23) * sign(rot_vel[0]) * math.cos(car_rotation.roll - rot_vel[2] / 120) - math.sqrt(abs(rot_vel[1]) / 6.23) * sign(rot_vel[1]) * math.sin(car_rotation.roll - rot_vel[2] / 120) * math.cos(car_rotation.pitch)
    c_yaw = vd_yaw - math.sqrt(abs(rot_vel[1]) / 4.555) * sign(rot_vel[1]) * math.cos(car_rotation.roll - rot_vel[2] / 120) * math.cos(car_rotation.pitch) - math.sqrt(abs(rot_vel[0]) / 4.555) * sign(rot_vel[0]) * -math.sin(car_rotation.roll - rot_vel[2] / 120)
    if abs(c_pitch) > abs(c_yaw):
        c_pitch, c_yaw = c_pitch / abs(c_pitch), c_yaw / abs(c_pitch)
    elif abs(c_yaw) > abs(c_pitch):
        c_pitch, c_yaw = c_pitch / abs(c_yaw), c_yaw / abs(c_yaw)
    return c_pitch, c_yaw