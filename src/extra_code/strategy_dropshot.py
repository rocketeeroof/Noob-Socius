from util.vec import Vec3
from util.orientation import Orientation

from extra_code.ballread import *
from extra_code.moves import *
from extra_code.extrafunc import *

class strategy_dropshot():
    def __init__(self):
        self.playerMoves = {}
        self.boost_class = None

    def run(self, packet, index):
        my_car = packet.car_info.players[index]