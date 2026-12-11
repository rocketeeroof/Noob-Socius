import math

def get_acceleration(v, boost = 0):
    '''
    Get the car's acceleration curve in a straight line.
    '''
    vels = [v]
    dists = [0]
    boost_ticks = math.ceil(boost * 3.6)
    boost_k = 595 / 72
    vel_k1 = 347 / 350
    first_m1 = 40 / 3
    vel_k2 = 104 / 120
    first_m2 = 188
    for i in range(boost_ticks):
        v = vels[-1]
        if v <= 1400:
            vels.append(vel_k1 * v + first_m1 + boost_k)
        elif v < 1410:
            vels.append(vel_k2 * v + first_m2 + boost_k)
        else:
            vels.append(min(v + boost_k, 2300))
        dists.append(dists[-1] + vels[-1] / 120)
    for i in range(720 - boost_ticks):
        v = vels[-1]
        if v <= 1400:
            vels.append(vel_k1 * v + first_m1)
        elif v < 1410:
            vels.append(vel_k2 * v + first_m2)
        else:
            vels.append(v)
        dists.append(dists[-1] + vels[-1] / 120)
    return dists, vels
        
def get_acceleration_boostless(v):
    '''
    Get the car's acceleration curve in a straight line (no boost).
    '''
    vels = [v]
    dists = [0]
    boost_k = 595 / 72
    vel_k1 = 347 / 350
    first_m1 = 40 / 3
    vel_k2 = 104 / 120
    first_m2 = 188
    for i in range(720):
        v = vels[-1]
        if v <= 1400:
            vels.append(vel_k1 * v + first_m1)
        elif v < 1410:
            vels.append(vel_k2 * v + first_m2)
        else:
            vels.append(v)
        dists.append(dists[-1] + vels[-1] / 120)
    return dists, vels