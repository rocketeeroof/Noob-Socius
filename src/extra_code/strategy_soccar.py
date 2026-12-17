from util.vec import Vec3
from util.orientation import Orientation

from extra_code.ballread import *
from extra_code.moves import *
from extra_code.extrafunc import *

from extra_code.strategy_general import *

from extra_code.moves.soccar.kickoff import *
from extra_code.moves.soccar.straight_ball_shot import *
from extra_code.moves.soccar.aerial import *
from extra_code.moves.rumble import *
from extra_code.moves.dropshot import *
from extra_code.moves.hoops import *

from extra_code.transfer_packets import *

class strategy_soccar(strategy_general):
    def __init__(self):
        super().__init__()

    def run(self, packet: superpacket, index):
        # self.set_move_all(packet, kickoff())
        if packet.abstract_info.get_match_phase() == "Kickoff":
            self.set_move_all(packet, kickoff())
        else:
            # self.set_move_all(packet, straight_ball_shot("Single"))
            self.set_move_all(packet, aerial(True))
        self.confirm_own_move(packet.car_info.index)
        self.execute_own_move(packet)