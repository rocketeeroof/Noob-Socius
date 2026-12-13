from scummy_util.superpacket import superpacket
from util.vec import Vec3

class basic_self_transfer():
    def __init__(self, packet: superpacket):
        self.index = packet.car_info.index
        self.my_car = packet.car_info.players[self.index]
        self.car_location = Vec3(self.my_car.physics.location)
        self.car_velocity = Vec3(self.my_car.physics.velocity)
        self.car_rotation = self.my_car.physics.rotation
        self.car_angular_velocity = Vec3(self.my_car.physics.angular_velocity)
        self.boost = self.my_car.boost