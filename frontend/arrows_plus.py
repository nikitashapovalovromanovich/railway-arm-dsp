from arrows_base import BasePlusArrow

# Названия отражают направление: UpLineDownLeft, UpLineDownRight и т.д.

class ARMUpLineUpLeft(BasePlusArrow):
    # Плюсовая стрелка: диагональ вверх-влево
    def draw(self): 
        self._draw_up_arrow(1, 1)
        print(f"[DEBUG ARMUpLineUpLeft] horizontal_fill_ids = {self.horizontal_fill_ids}")
        print(f"[DEBUG ARMUpLineUpLeft] diagonal_fill_ids = {self.diagonal_fill_ids}")
        print(f"[DEBUG ARMUpLineUpLeft] line_ids = {self.line_ids}")
        self.draw_name()

class ARMUpLineUpRight(BasePlusArrow):
    # Плюсовая стрелка: диагональ вверх-вправо
    def draw(self): 
        self._draw_up_arrow(-1, 1)
        print(f"[DEBUG ARMUpLineUpRight] horizontal_fill_ids = {self.horizontal_fill_ids}")
        print(f"[DEBUG ARMUpLineUpRight] diagonal_fill_ids = {self.diagonal_fill_ids}")
        print(f"[DEBUG ARMUpLineUpRight] line_ids = {self.line_ids}")
        self.draw_name()

class ARMUpLineDownLeft(BasePlusArrow):
    # Плюсовая стрелка: диагональ вниз-влево
    def draw(self): 
        self._draw_up_arrow(1, -1)
        print(f"[DEBUG ARMUpLineDownLeft] horizontal_fill_ids = {self.horizontal_fill_ids}")
        print(f"[DEBUG ARMUpLineDownLeft] diagonal_fill_ids = {self.diagonal_fill_ids}")
        print(f"[DEBUG ARMUpLineDownLeft] line_ids = {self.line_ids}")
        self.draw_name()

class ARMUpLineDownRight(BasePlusArrow):
    # Плюсовая стрелка: диагональ вниз-вправо
    def draw(self): 
        self._draw_up_arrow(-1, -1)
        print(f"[DEBUG ARMUpLineDownRight] horizontal_fill_ids = {self.horizontal_fill_ids}")
        print(f"[DEBUG ARMUpLineDownRight] diagonal_fill_ids = {self.diagonal_fill_ids}")
        print(f"[DEBUG ARMUpLineDownRight] line_ids = {self.line_ids}")
        self.draw_name()

# Short версии
class ARMUpLineUpLeftShort(BasePlusArrow):
    def draw(self): 
        self._draw_up_arrow_short_left(1, 1)
        print(f"[DEBUG ARMUpLineUpLeftShort] horizontal_fill_ids = {self.horizontal_fill_ids}")
        print(f"[DEBUG ARMUpLineUpLeftShort] line_ids = {self.line_ids}")
        self.draw_name()

class ARMUpLineUpRightShort(BasePlusArrow):
    def draw(self): 
        self._draw_up_arrow_short_left(-1, 1)
        print(f"[DEBUG ARMUpLineUpRightShort] horizontal_fill_ids = {self.horizontal_fill_ids}")
        print(f"[DEBUG ARMUpLineUpRightShort] line_ids = {self.line_ids}")
        self.draw_name()

class ARMUpLineDownLeftShort(BasePlusArrow):
    def draw(self): 
        self._draw_up_arrow_short_left(1, -1)
        print(f"[DEBUG ARMUpLineDownLeftShort] horizontal_fill_ids = {self.horizontal_fill_ids}")
        print(f"[DEBUG ARMUpLineDownLeftShort] line_ids = {self.line_ids}")
        self.draw_name()

class ARMUpLineDownRightShort(BasePlusArrow):
    def draw(self): 
        self._draw_up_arrow_short_left(-1, -1)
        print(f"[DEBUG ARMUpLineDownRightShort] horizontal_fill_ids = {self.horizontal_fill_ids}")
        print(f"[DEBUG ARMUpLineDownRightShort] line_ids = {self.line_ids}")
        self.draw_name()

# Copy версии (только одна линия)
class ARMUpLineUpLeftCopy(BasePlusArrow):
    def draw(self): 
        self._draw_up_arrow_short_left_only(1, 1)
        print(f"[DEBUG ARMUpLineUpLeftCopy] horizontal_fill_ids = {self.horizontal_fill_ids}")
        print(f"[DEBUG ARMUpLineUpLeftCopy] line_ids = {self.line_ids}")
        self.draw_name()

class ARMUpLineUpRightCopy(BasePlusArrow):
    def draw(self): 
        self._draw_up_arrow_short_right_only(1, 1)
        print(f"[DEBUG ARMUpLineUpRightCopy] horizontal_fill_ids = {self.horizontal_fill_ids}")
        print(f"[DEBUG ARMUpLineUpRightCopy] line_ids = {self.line_ids}")
        self.draw_name()

class ARMUpLineDownLeftCopy(BasePlusArrow):
    def draw(self): 
        self._draw_down_arrow_short_left_only(1, 1)
        print(f"[DEBUG ARMUpLineDownLeftCopy] horizontal_fill_ids = {self.horizontal_fill_ids}")
        print(f"[DEBUG ARMUpLineDownLeftCopy] line_ids = {self.line_ids}")
        self.draw_name()

class ARMUpLineDownRightCopy(BasePlusArrow):
    def draw(self): 
        self._draw_down_arrow_short_right_only(1, 1)
        print(f"[DEBUG ARMUpLineDownRightCopy] horizontal_fill_ids = {self.horizontal_fill_ids}")
        print(f"[DEBUG ARMUpLineDownRightCopy] line_ids = {self.line_ids}")
        self.draw_name()