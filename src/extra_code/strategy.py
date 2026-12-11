from util.vec import Vec3
from util.orientation import Orientation

from extra_code.ballread import *
from extra_code.moves import *
from extra_code.extrafunc import *

def distance_measure_to_goal(player, packet, i):
    return -(Vec3(player.physics.location) - Vec3(packet.goals[player.team].location)).flat().length()

def distance_measure_to_ball(player, packet, i):
    return -(Vec3(player.physics.location) - Vec3(packet.balls[0].physics.location)).flat().length()

def distance_measure_to_middle(player, packet, i):
    return -Vec3(player.physics.location).length()

def xy_measure(player, packet, i):
    return -player.physics.location.x * sign(player.physics.location.y) * (1 - 2 * bool(player.team == 1))

def position_condition(player, packet, i):
    return bool((packet.balls[0].physics.location.y - player.physics.location.y) * (1 - 2 * bool(player.team == 1)) + bool(player.physics.velocity.y * (1 - 2 * bool(player.team == 1)) > -200) * 1000 > 0) * 1000000

def index_measure(player, packet, i):
    return -i

class strategy():
    def __init__(self):
        self.playerMoves = {}
        self.teamplay = ball_read_team()
        self.boost_class = None

    def run(self, packet, index):
        my_car = packet.players[index]

        # Get the indexes of every teammate and the size of the team
        self.boost_class = boost_pads(packet)
        car_locations = []
        car_velocities = []
        car_orientations = []
        car_boosts = []
        for i in range(packet.teammates.team_size + packet.opponents.team_size):
            p = packet.players[i]
            car_locations.append(Vec3(p.physics.location))
            car_velocities.append(Vec3(p.physics.velocity))
            car_orientations.append(Orientation(p.physics.rotation))
            car_boosts.append(p.boost)
        # The ball
        ball_location = Vec3(packet.balls[0].physics.location)
        ball_velocity = Vec3(packet.balls[0].physics.velocity)
        ball_states = packet.ball_states
        packet.extra_values.travel_d = [[], []]
        packet.extra_values.travel_v = [[], []]
        packet.extra_values.travel_d[1], packet.extra_values.travel_v[1] = get_acceleration(car_velocities[index].flat().length(), car_boosts[index])
        packet.extra_values.travel_d[0], packet.extra_values.travel_v[0] = get_acceleration_boostless(car_velocities[index].flat().length())
        # Team roles
        experiment = False
        if experiment == False:
            lines = self.teamplay.get_horizontal_lines(packet)
            usable_i = []
            for i in packet.teammates.indexes:
                usable_i.append(i)
            if str(packet.match_info.match_phase) == "MatchPhase.Countdown":
                for i in packet.teammates.indexes:
                    self.playerMoves[i] = drive_to(Vec3(0, 0, 0), Vec3(1, 0, 0), 0, 1, 0, False)
            elif str(packet.match_info.match_phase) == "MatchPhase.Kickoff":
                usable_i, attacker = self.evaluate_team(usable_i, [-math.inf, -math.inf, -math.inf], packet, [distance_measure_to_middle, xy_measure, index_measure])
                usable_i, defender = self.evaluate_team(usable_i, [-math.inf, -math.inf, -math.inf], packet, [distance_measure_to_goal, index_measure])
                for i in packet.teammates.indexes:
                    if attacker == i:
                        self.playerMoves[i] = drive_to(Vec3(0, 0, 0), Vec3(packet.goals[1 - packet.players[i].team].location), 0, 0, 0, False)
                    elif defender == i:
                        self.playerMoves[i] = drive_to(Vec3(packet.goals[packet.players[i].team].location), Vec3(1, 0, 0), 100, False, 1, True)
                    else:
                        self.playerMoves[i] = generic_drive_to(Vec3(self.boost_class.nearest_big_pad(car_locations[i], Vec3(packet.goals[packet.players[i].team].location)).location), True)
            else:
                goal_dir = Vec3(0, sign(packet.goals[1 - packet.players[i].team].location.y) * 92.75, 0)
                usable_i, attacker = self.evaluate_team(usable_i, [-math.inf, -math.inf], packet, [position_condition, distance_measure_to_ball, index_measure])
                usable_i, defender = self.evaluate_team(usable_i, [-math.inf, -math.inf, -math.inf], packet, [distance_measure_to_goal, index_measure])
                for i in packet.teammates.indexes:
                    if attacker == i:
                        used_mode = "Double Jump"
                        if ball_velocity.z**2 / 1300 + ball_location.z < 130:
                            used_mode = "Chip"
                        self.playerMoves[i] = ShootBall(Vec3(packet.goals[1 - packet.players[i].team].location), goal_dir, used_mode, True)
                    elif defender == i:
                        self.playerMoves[i] = drive_to(Vec3(packet.goals[packet.players[i].team].location), Vec3(1, 0, 0), 100, True, 1, True)
                    else:
                        if car_locations[i].y * sign(packet.goals[packet.players[i].team].location.y) < 4500 and car_boosts[i] < 100:
                            boost_pos = Vec3(self.boost_class.nearest_big_pad(car_locations[i], Vec3(packet.goals[packet.players[i].team].location)).location)
                            self.playerMoves[i] = drive_to(boost_pos, (boost_pos - car_locations[i]), 0, True, 0, False)
                        else:
                            self.playerMoves[i] = drive_to(Vec3(packet.goals[packet.players[i].team].location), Vec3(1, 0, 0), 100, True, 1, True)
        else:
            for i in packet.teammates.indexes:
                self.playerMoves[i] = new_drive_to(Vec3(0, 0, 0))
        # Run the moves
        self.playerMoves[index].run(packet, index)

    def evaluate_team(self, used_indexes, start_score, packet, measuring_funcs, remove_winner_from_list = False):
        best_score = start_score
        best_index = 0
        score_count = len(measuring_funcs)
        for i in used_indexes:
            current_score = []
            func_i = 0
            # Get the current score
            for l in range(score_count):
                current_score.append(measuring_funcs[l](packet.players[i], packet, i))
            for l in range(score_count):
                if current_score[l] > best_score[l]:
                    best_score = current_score
                    best_index = i
                    break
                if current_score[l] < best_score[l]:
                    break
        if remove_winner_from_list == True:
            used_indexes.remove(best_index)
        return used_indexes, best_index

class beat_seer():
    def __init__(self):
        self.playerMoves = {}
        self.prev_match_phase = ""

    def run(self, packet, index):
        my_car = packet.players[index]

        # Get the indexes of every teammate and the size of the team
        car_locations = []
        car_velocities = []
        car_orientations = []
        car_boosts = []
        for i in range(packet.teammates.team_size + packet.opponents.team_size):
            p = packet.players[i]
            car_locations.append(Vec3(p.physics.location))
            car_velocities.append(Vec3(p.physics.velocity))
            car_orientations.append(Orientation(p.physics.rotation))
            car_boosts.append(p.boost)
            p = packet.players[i]
        match_phase = str(packet.match_info.match_phase)
        if match_phase == "MatchPhase.Kickoff" and self.prev_match_phase == "MatchPhase.Countdown":
            packet.controller.cheese_flip(packet.og_packet)
        for i in packet.teammates.indexes:
            if self.playerMoves.get(i) == None or str(packet.match_info.match_phase) == "MatchPhase.Countdown" or self.playerMoves[i].__class__ != drive_to:
                self.playerMoves[i] = drive_to(Vec3(0, 0, 0), None, 0, 1, 0, Vec3(my_car.physics.location).flat().length() <= (Vec3(my_car.physics.velocity).flat().length()**2 - 2000**2) / 6000)
        # Run the moves
        self.playerMoves[index].run(packet, index)

        self.prev_match_phase = match_phase