
class strategy_general():
    def __init__(self):
        self.playerMoves = {}
        self.used_move_self = None

    def set_move_all(self, packet, func):
        '''
        Assign a role to every car in the team
        '''
        for i in packet.car_info.teammates.indexes:
            self.playerMoves[i] = func

    def set_move(self, index, func):
        '''
        Assigns a role to a teammate:

        index: int = a single car
        index: list[int] = multiple cars
        '''
        if index.__class__ == int:
            self.playerMoves[index] = func
        elif index.__class__ == list:
            for i in list:
                self.playerMoves[i] = func

    def confirm_own_move(self, index):
        self.used_move_self = self.playerMoves[index]

    def execute_own_move(self, packet):
        self.used_move_self.run(packet)