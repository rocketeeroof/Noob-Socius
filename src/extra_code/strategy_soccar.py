from util.vec import Vec3
from util.orientation import Orientation

from extra_code.ballread import *
from extra_code.moves import *
from extra_code.extrafunc import *

from extra_code.strategy_general import *

from extra_code.moves.soccar.kickoff import *
from extra_code.moves.soccar.straight_ball_shot import *
from extra_code.moves.soccar.refuel import *
from extra_code.moves.soccar.aerial import *
from extra_code.moves.drive_to import *
from extra_code.moves.rumble import *
from extra_code.moves.dropshot import *
from extra_code.moves.hoops import *

from extra_code.transfer_packets import *

class strategy_soccar(strategy_general):
    def __init__(self):
        super().__init__()

    def furthest_to_point(self, packet: superpacket, pos):
        best_score = 0
        best_index = -1
        for i in packet.car_info.teammates.indexes:
            score = Vec3(packet.car_info.players[i].physics.location).dist(pos)
            if score > best_score:
                best_score = score
                best_index = i
        return best_index

    def nearest_to_point(self, packet: superpacket, pos):
        best_score = math.inf
        best_index = -1
        for i in packet.car_info.teammates.indexes:
            score = Vec3(packet.car_info.players[i].physics.location).dist(pos)
            if score < best_score:
                best_score = score
                best_index = i
        return best_index

    def nearest_and_furthest_to_point(self, packet: superpacket, pos = Vec3(0, 0, 0)):
        lowest_score = math.inf
        highest_score = 0
        lowest_index = -1
        highest_index = -1
        for i in packet.car_info.teammates.indexes:
            score = Vec3(packet.car_info.players[i].physics.location).dist(pos)
            if score < lowest_score:
                lowest_score = score
                lowest_index = i
            if score > highest_score:
                highest_score = score
                highest_index = i
        return lowest_index, highest_index

    def run(self, packet: superpacket, index):
        # self.set_move_all(packet, kickoff())
        if packet.abstract_info.get_match_phase() == "Kickoff":
            attack_index, defense_index = self.nearest_and_furthest_to_point(packet)
            for i in packet.car_info.teammates.indexes:
                if i == attack_index:
                    self.set_move(i, kickoff())
                elif i == defense_index:
                    self.set_move(i, drive_to(Vec3(packet.ball_info.goals[packet.car_info.team].location), 100, False, True, 0))
                else:
                    self.set_move(i, refuel(1, Vec3(4000 * sign(packet.car_info.players[i].physics.location.x), 5000 * sign(packet.car_info.players[i].physics.location.y), 0)))
        else:
            self.set_move_all(packet, refuel(1, Vec3(0, 0, 0)))
            # self.set_move_all(packet, straight_ball_shot("Single"))
        self.confirm_own_move(packet.car_info.index)
        self.execute_own_move(packet)