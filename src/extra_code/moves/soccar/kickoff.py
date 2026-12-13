from scummy_util.superpacket import superpacket
from extra_code.transfer_packets import *
from scummy_util.moremath import *

class kickoff():
    def __init__(self):
        self.kickoff_type = "Normal"

    def run(self, packet: superpacket):
        self_in_packet = basic_self_transfer(packet)
        packet.controller.basic_drive_to(self_in_packet, Vec3(0, 0, 0), 1, True)
        if 2200 >= self_in_packet.car_velocity.length() >= 800:
            packet.controller.speed_flip(packet.og_packet, -sign(self_in_packet.car_location.x * self_in_packet.car_location.y, 1))