class render():
    def __init__(self, renderer):
        self.renderer = renderer
        self.lines = []
        self.texts = []
        self.texts_2d = []
        self.points = []
        self.points_2d = []

    def reset(self):
        self.reset_lines()
        self.reset_texts()
        self.reset_texts_2d()
        self.reset_points()
        self.reset_points_2d()

    def reset_lines(self):
        self.lines = []

    def reset_texts(self):
        self.texts = []

    def reset_points(self):
        self.points = []

    def reset_texts_2d(self):
        self.texts_2d = []

    def reset_points_2d(self):
        self.points_2d = []

    def add_line(self, p1, p2, colour):
        self.lines.append([p1, p2, colour])

    def add_text(self, text, pos, scale, foreground):
        self.texts.append([text, pos, scale, foreground])

    def add_text_2d(self, text, x, y, scale, foreground):
        self.texts_2d.append([text, x, y, scale, foreground])

    def add_text_advanced(self, text, pos, scale, foreground, background, h_align, v_align):
        self.texts.append([text, pos, scale, foreground, background, h_align, v_align])

    def add_point(self, pos, width, height, colour):
        self.points.append([pos, width, height, colour])

    def add_point_2d(self, x, y, width, height, colour):
        self.points_2d.append([x, y, width, height, colour])

    def add_point_advanced(self, pos, width, height, colour, h_align, v_align):
        self.points.append([pos, width, height, colour, h_align, v_align])

    def draw(self):
        self.renderer.begin_rendering()

        for o in self.lines:
            self.renderer.draw_line_3d(o[0], o[1], o[2])
        for o in self.texts:
            if o == o[:4]:
                self.renderer.draw_string_3d(o[0], o[1], o[2], o[3])
            else:
                self.renderer.draw_string_3d(o[0], o[1], o[2], o[3], o[4], o[5], o[6])
        for o in self.points:
            if o == o[:4]:
                self.renderer.draw_rect_3d(o[0], o[1], o[2], o[3])
            else:
                self.renderer.draw_rect_3d(o[0], o[1], o[2], o[3], o[4], o[5])
        for o in self.texts_2d:
            self.renderer.draw_string_2d(o[0], o[1], o[2], o[3], o[4])
        for o in self.points_2d:
            self.renderer.draw_rect_2d(o[0], o[1], o[2], o[3], o[4])

        self.renderer.end_rendering()