from arrows_base import BaseMinusArrow

class ARMLineDownRight(BaseMinusArrow):
    # Минусовая стрелка: диагональ вниз-вправо
    def draw(self): 
        self._draw_arrow(1, 1)
        self.draw_name()

class ARMLineDownLeft(BaseMinusArrow):
    # Минусовая стрелка: диагональ вниз-влево
    def draw(self): 
        self._draw_arrow(-1, 1)
        self.draw_name()

class ARMLineUpRight(BaseMinusArrow):
    # Минусовая стрелка: диагональ вверх-вправо
    def draw(self): 
        self._draw_arrow(1, -1)
        self.draw_name()

class ARMLineUpLeft(BaseMinusArrow):
    # Минусовая стрелка: диагональ вверх-влево
    def draw(self): 
        self._draw_arrow(-1, -1)
        self.draw_name()

# Версии без линии
class ARMLineDownRightNoLine(BaseMinusArrow):
    def draw(self): 
        self._draw_arrow_no_line(1, 1)
        self.draw_name()

class ARMLineDownLeftNoLine(BaseMinusArrow):
    def draw(self): 
        self._draw_arrow_no_line(-1, 1)
        self.draw_name()

class ARMLineUpRightNoLine(BaseMinusArrow):
    def draw(self): 
        self._draw_arrow_no_line(1, -1)
        self.draw_name()

class ARMLineUpLeftNoLine(BaseMinusArrow):
    def draw(self): 
        self._draw_arrow_no_line(-1, -1)
        self.draw_name()