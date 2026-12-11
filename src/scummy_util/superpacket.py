from rlbot.flat import Rotator
from scummy_util.controller import controller
from scummy_util.render import render

class superpacket():
    def __init__(self, renderer):
        # packet
        self.og_packet = None
        self.players = None
        self.teammates = None
        self.opponents = None
        self.balls = None
        self.teams = None
        self.match_info = None
        # field info
        self.boost_pads = None
        self.goals = None
        # other
        self.ball_slices = None
        self.extra_values = extra_values()
        self.saved_values = saved_values()
        self.controller = controller()
        self.render = render(renderer)

    def update(self, packet, field_info, ball_prediction, index):
        self.og_packet = packet
        self.players = packet.players
        self.teammates = players_in_team()
        self.opponents = players_in_team()
        for i in range(len(self.players)):
            if self.players[i].team == self.players[index].team:
                self.teammates.indexes.append(i)
                self.teammates.team_size += 1
            else:
                self.opponents.indexes.append(i)
                self.opponents.team_size += 1
        self.balls = packet.balls
        self.teams = packet.teams
        self.match_info = packet.match_info
        # field info
        self.boost_pads = field_info.boost_pads
        self.boost_pads_packet = packet.boost_pads
        self.goals = field_info.goals
        # other
        self.ball_states = ball_prediction.slices
        self.extra_values = extra_values()
        self.controller = controller()

class extra_values():
    def __init__(self):
        self.x = 0

class saved_values():
    def __init__(self):
        self.prev_rot = Rotator(0, 0, 0)
        self.prev_frame_nr = 0

class players_in_team():
    def __init__(self):
        self.team_size = 0
        self.indexes = []