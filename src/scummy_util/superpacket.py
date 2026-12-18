from rlbot.flat import Rotator
from scummy_util.controller import controller
from scummy_util.render import render

class gamemode():
    def __init__(self, config):
        self.mode = config.game_mode

    def get_gamemode(self):
        return str(self.mode)

    def is_gamemode(self, equal):
        return self.get_gamemode() == "GameMode." + equal

class superpacket():
    def __init__(self, renderer, config):
        # packet
        self.og_packet = None
        self.car_info = cars()
        self.ball_info = balls()
        self.boost_pad_info = boost_pads()
        self.abstract_info = abstract_situation(renderer, config)
        self.controller = controller()

    def update(self, packet, field_info, ball_prediction, index):
        self.og_packet = packet
        self.car_info.update(index, packet.players, packet.teams)
        self.ball_info.update(packet.balls, ball_prediction.slices, field_info.goals)
        self.boost_pad_info.update(field_info.boost_pads, packet.boost_pads)
        self.abstract_info.update(packet.match_info)
        self.controller = controller()

class cars():
    def __init__(self):
        self.players = None
        self.teammates = None
        self.opponents = None
        self.teams = None
        self.index = 0
        self.team = 0

    def update(self, index, players, teams):
        self.players = players
        self.teammates = players_in_team()
        self.opponents = players_in_team()
        self.teams = teams
        self.index = index
        self.team = self.players[index].team
        for i in range(len(self.players)):
            if self.players[i].team == self.team:
                self.teammates.indexes.append(i)
                self.teammates.team_size += 1
            else:
                self.opponents.indexes.append(i)
                self.opponents.team_size += 1

class balls():
    def __init__(self):
        self.balls = None
        self.ball_states = None
        self.goals = None

    def update(self, balls, ball_states, goals):
        self.balls = balls
        self.ball_states = ball_states
        self.goals = goals

class boost_pads():
    def __init__(self):
        self.field = None
        self.packet = None

    def update(self, field, packet):
        self.field = field
        self.packet = packet

class abstract_situation():
    def __init__(self, renderer, config):
        self.match_info = None
        self.extra_values = extra_values()
        self.saved_values = saved_values()
        self.render = render(renderer)
        self.gamemode = gamemode(config)

    def get_match_phase(self):
        return str(self.match_info.match_phase)[11:]

    def update(self, match_info):
        self.match_info = match_info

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