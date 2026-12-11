from scummy_util.render import render

class debugger():
    def __init__(self, renders: render):
        self.renders = renders
    
    def evaluate_bool(self, if_statement, x, y, name):
        self.renders.add_text_2d(name, x, y, 1, self.renders.renderer.white)
        if if_statement:
            self.renders.add_point_2d(x + len(name) * 0.007, y, 0.012, 0.02, self.renders.renderer.green)
        else:
            self.renders.add_point_2d(x + len(name) * 0.007, y, 0.012, 0.02, self.renders.renderer.red)
        return if_statement