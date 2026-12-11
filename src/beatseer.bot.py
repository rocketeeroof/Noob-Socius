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
from extra_code.strategy import beat_seer as strategy

import math


class MyBot(Bot):
    active_sequence: Sequence | None = None
    boost_pad_tracker: BoostPadTracker = BoostPadTracker()

    @override
    def initialize(self):
        # Set up information about the boost pads now that the game is active and the info is available
        self.boost_pad_tracker.initialize_boosts(self.field_info)
        self.superpacket = superpacket(self.renderer)
        self.strategy = strategy()

    @override
    def get_output(self, packet: GamePacket) -> ControllerState:
        self.boost_pad_tracker.update_boost_status(packet)

        if len(packet.balls) == 0:
            return ControllerState()
        
        if self.superpacket.controller.active_sequence is not None and not self.superpacket.controller.active_sequence.done:
            return self.superpacket.controller.active_sequence.tick(packet)

        car_rotation = packet.players[self.index].physics.rotation
        self.superpacket.saved_values.rot_vel = [(car_rotation.pitch - self.superpacket.saved_values.prev_rot.pitch) * 120 / max(abs(packet.match_info.frame_num - self.superpacket.saved_values.prev_frame_nr), 1), yaw_conversion(self.superpacket.saved_values.prev_rot.yaw, car_rotation.yaw) * 120 / max(abs(packet.match_info.frame_num - self.superpacket.saved_values.prev_frame_nr), 1) * math.cos(car_rotation.pitch), roll_conversion(self.superpacket.saved_values.prev_rot.roll, car_rotation.roll) * 120 / max(abs(packet.match_info.frame_num - self.superpacket.saved_values.prev_frame_nr), 1)]
        
        self.superpacket.update(packet, self.field_info, self.ball_prediction, self.index)
        self.superpacket.render.reset()

        self.strategy.run(self.superpacket, self.index)

        self.superpacket.render.draw()
        # Memory
        self.superpacket.saved_values.prev_rot = self.superpacket.players[self.index].physics.rotation
        self.superpacket.saved_values.prev_frame_nr = packet.match_info.frame_num

        return self.superpacket.controller.controls

if __name__ == "__main__":
    MyBot("scumclass/noob_beat_seer").run()
