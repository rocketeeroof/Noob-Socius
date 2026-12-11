from util.vec import Vec3

def readBallSub(ball_prediction, major_tick, minor_tick, condition, condition_vars = []):
    '''
    Reads the ball prediction, skipping ticks to reduce cost at the slight risk of missing an opportunity.
    '''
    states = ball_prediction
    for i in range(major_tick - 1, 720, major_tick):
        tick_nr = i + 1
        bp = states[i]
        if condition(bp, tick_nr, condition_vars):
            for l in range(i - major_tick + minor_tick, i, minor_tick):
                tick_nr = l + 1
                bp = states[l]
                if condition(bp, tick_nr, condition_vars):
                    return tick_nr
    return 0

def readBallExtreme(ball_prediction, condition, condition_vars = []):
    '''
    Reads the ball prediction one tick at a time, expensive with no missed ticks.
    '''
    states = ball_prediction
    for i in range(720):
        tick_nr = i + 1
        bp = states[i]
        if condition(bp, tick_nr, condition_vars):
            return tick_nr
    return 0

def predictShot(bp, tick_nr, vars):
    return tick_nr / 120 * vars[1] >= Vec3(bp.physics.location).flat().dist(Vec3(vars[0].flat()))

def predictShotV2(bp, tick_nr, vars):
    return vars[1][tick_nr] >= Vec3(bp.physics.location).flat().dist(Vec3(vars[0].flat()))