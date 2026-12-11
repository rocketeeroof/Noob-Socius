import math
import matplotlib.pyplot as plt
import numpy as np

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
        new_d, new_v = distance_travelled_function_boostless(max(t - boost_t, 0), new_d, new_v)
    return new_d, new_v

'''
Test
'''
'''
x = []
y11 = []
y12 = []
y21 = []
y22 = []
for i in range(721):
    x.append(i)
    d, v = distance_travelled_function_boostless(i / 120)
    y11.append(d)
    y12.append(v)
    d, v = distance_travelled_function_unlimited_boost(i / 120)
    y21.append(d)
    y22.append(v)


plt.plot(x, y21)
plt.plot(x, y22)
plt.show()
'''
'''
for ticks_moving in range(720):
    print("Testing " + str(ticks_moving) + " moving!")
    biggest_gain = 0
    biggest_gain_b = 0
    for ticks_boosting in range(1, ticks_moving + 1):
        sample_d, sample_v = distance_travelled_function_limited_boost(ticks_moving / 120, ticks_boosting / 3.6)
        best_d = sample_d
        optimal_boost_wait = 0
        for offset in range(ticks_moving - ticks_boosting):
            d, v = distance_travelled_function_boostless(offset / 120)
            d, v = distance_travelled_function_limited_boost((ticks_moving - offset) / 120, ticks_boosting / 3.6, d, v)
            if d > best_d:
                best_d = d
                optimal_boost_wait = offset
        if best_d > sample_d:
            score = best_d - sample_d
            if score > biggest_gain:
                biggest_gain = score
                biggest_gain_b = ticks_boosting
            # print("Results for " + str(ticks_moving) + "ticks moving & " + str(ticks_boosting) + " ticks boosting: Best delay: " + str(offset) + " (" + str(best_d) + " / " + str(sample_d) + ")")
    print("Maximum gain: " + str(biggest_gain) + "(+" + str(biggest_gain_b) + " ticks boosting)")
'''

x = []
y11 = []
y12 = []
for ticks_moving in range(720):
    print("Testing " + str(ticks_moving) + " moving!", end=" ")
    first_gain = 0
    last_gain = 0
    for ticks_boosting in range(1, ticks_moving + 1):
        sample_d, sample_v = distance_travelled_function_limited_boost(ticks_moving / 120, ticks_boosting / 3.6)
        best_d = sample_d
        optimal_boost_wait = 0
        for offset in range(ticks_moving - ticks_boosting):
            d, v = distance_travelled_function_boostless(offset / 120)
            d, v = distance_travelled_function_limited_boost((ticks_moving - offset) / 120, ticks_boosting / 3.6, d, v)
            if d > best_d:
                best_d = d
                optimal_boost_wait = offset
                break
        if best_d > sample_d:
            if first_gain == 0:
                first_gain = ticks_boosting
            last_gain = ticks_boosting
            # print("Results for " + str(ticks_moving) + "ticks moving & " + str(ticks_boosting) + " ticks boosting: Best delay: " + str(offset) + " (" + str(best_d) + " / " + str(sample_d) + ")")
        elif last_gain > 0:
            break
    print("Gain window: " + str(first_gain) + " - " + str(last_gain))
    x.append(ticks_moving)
    y11.append(first_gain)
    y12.append(last_gain)

plt.plot(x, y11)
plt.plot(x, y12)
plt.show()