from typing import override

from rlbot.flat import BallAnchor, ControllerState, GamePacket
from rlbot.managers import Bot
from rlbot_flatbuffers import CarAnchor

from util.ball_prediction_analysis import find_slice_at_time
from util.boost_pad_tracker import BoostPadTracker
from util.drive import steer_toward_target
from util.sequence import ControlStep, Sequence
from util.vec import Vec3
from util.orientation import Orientation

from scummy_util.controller import controller
from scummy_util.superpacket import superpacket
from extra_code.carread import yaw_conversion, roll_conversion

from extra_code.strategy_soccar import strategy_soccar
from extra_code.strategy_rumble import strategy_rumble
from extra_code.strategy_dropshot import strategy_dropshot
from extra_code.strategy_hoops import strategy_hoops

import math


class MyBot(Bot):
    active_sequence: Sequence | None = None
    boost_pad_tracker: BoostPadTracker = BoostPadTracker()

    @override
    def initialize(self):
        # Set up information about the boost pads now that the game is active and the info is available
        self.boost_pad_tracker.initialize_boosts(self.field_info)
        self.superpacket = superpacket(self.renderer, self.match_config)
        # The strategy for each given gamemode
        if self.superpacket.abstract_info.gamemode.is_gamemode("Rumble"):
            print("Rumble engaged!")
            self.strategy = strategy_rumble()
        elif self.superpacket.abstract_info.gamemode.is_gamemode("Dropshot"):
            print("Dropshot engaged!")
            self.strategy = strategy_dropshot()
        elif self.superpacket.abstract_info.gamemode.is_gamemode("Hoops"):
            print("Hoops engaged!")
            self.strategy = strategy_hoops()
        else:
            print("Soccar engaged!")
            self.strategy = strategy_soccar()

    @override
    def get_output(self, packet: GamePacket) -> ControllerState:
        self.boost_pad_tracker.update_boost_status(packet)

        if len(packet.balls) == 0:
            return ControllerState()
        print(self.superpacket.controller.__class__)
        
        if self.superpacket.controller.active_sequence is not None and not self.superpacket.controller.active_sequence.done:
            return self.superpacket.controller.active_sequence.tick(packet)

        car_rotation = packet.players[self.index].physics.rotation
        saved_values = self.superpacket.abstract_info.saved_values
        saved_values.rot_vel = [
            (car_rotation.pitch - saved_values.prev_rot.pitch) * 120 / max(abs(packet.match_info.frame_num - saved_values.prev_frame_nr), 1), 
            yaw_conversion(saved_values.prev_rot.yaw, car_rotation.yaw) * 120 / max(abs(packet.match_info.frame_num - saved_values.prev_frame_nr), 1) * math.cos(car_rotation.pitch), 
            roll_conversion(saved_values.prev_rot.roll, car_rotation.roll) * 120 / max(abs(packet.match_info.frame_num - saved_values.prev_frame_nr), 1)
        ]
        
        self.superpacket.update(packet, self.field_info, self.ball_prediction, self.index)
        self.superpacket.abstract_info.render.reset()

        self.strategy.run(self.superpacket, self.index)

        self.superpacket.abstract_info.render.draw()
        # Memory
        saved_values.prev_rot = self.superpacket.car_info.players[self.index].physics.rotation
        saved_values.prev_frame_nr = packet.match_info.frame_num

        return self.superpacket.controller.controls


if __name__ == "__main__":
    MyBot("scumclass/noob_socius_v1").run()
