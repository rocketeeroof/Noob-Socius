from util.vec import Vec3
from util.orientation import Orientation

from extra_code.ballread import *
from extra_code.moves import *
from extra_code.extrafunc import *

from extra_code.strategy_general import *

from extra_code.moves.soccar.straight_ball_shot import *
from extra_code.moves.rumble import *
from extra_code.moves.dropshot.kickoff import *
from extra_code.moves.hoops import *

from extra_code.transfer_packets import *

class strategy_dropshot(strategy_general):
    def __init__(self):
        super().__init__()

    def run(self, packet, index):
        if packet.abstract_info.get_match_phase() == "Kickoff":
            self.set_move_all(packet, kickoff())
        else:
            # self.set_move_all(packet, straight_ball_shot("Single"))
            self.set_move_all(packet, straight_ball_shot("Single", aim_at_floor_dropshot))
        self.confirm_own_move(packet.car_info.index)
        self.execute_own_move(packet)