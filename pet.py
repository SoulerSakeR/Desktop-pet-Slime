import random, time, math
from PySide6.QtCore import Qt, QTimer, QPoint, QPointF
from PySide6.QtGui import QPainter, QColor, QBrush, QGuiApplication
from PySide6.QtWidgets import QApplication, QWidget, QMenu

from helper_function import make_pen

# Pet class
class Pet(QWidget):
    def __init__(self, name):
        super().__init__()
        self.w = 160
        self.h = 160
        self.resize(self.w, self.h)


        # color definition
        self.palettes = {
        "Original":     (QColor(90, 220, 170, 220),  QColor(40, 140, 120, 240)),
        "BlueSky":      (QColor(100, 180, 255, 220), QColor(50, 110, 180, 240)),
        "SunnyYellow":      (QColor(255, 200, 80, 220),  QColor(200, 140, 50, 240)),
        }
        self.palette_name = "Original"
        self.col_body, self.col_edge = self.palettes[self.palette_name]

        # Frameless + stay-on-top
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        #  Make it transparent
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setCursor(Qt.PointingHandCursor)

        # Core state
        self.name = name
        self.setWindowTitle(f"Pet-{self.name}")
        
        self.dragging = False
        self.drag_off = QPoint(0, 0)
        self.vy = 0.0
        self.last_t = time.time()
        self.blinking = False
        self.debug_bg = False  # Press F2 to see the background

        # Click and drag detection
        self._mouse_pressed = False
        self._press_pos = QPoint()
        self._press_time = 0.0
        self._click_threshold_px = 6
        self._click_threshold_s = 0.25

        # Hands-up animation
        self.hands_ticks = 0 

        # Wander state  
        now = time.time()
        # Main switch
        self.wander_enabled = True
        self.wander = False
        self.next_wander_time = now + random.uniform(4.0, 9.0)
        self.wander_end_time = 0.0

        # Walk_dir 1 is right and -1 left
        self.walk_dir = 1             
        self.walk_speed = 120.0        
        self.roll_phase = 0.0          

        # RPS game
        self.rps_last = None           
        self.rps_show_ticks = 0
        self.RPS_SHOW_FRAMES = 80     

        # Main loop (~62.5 FPS)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.on_tick)
        self.timer.start(16)

        # Blink timer
        self.blink_timer = QTimer(self)
        self.blink_timer.setSingleShot(True)
        self.blink_timer.timeout.connect(self._do_blink)
        self._schedule_next_blink()

        self.show()
        self.center_on_screen()

    # def set_name(self,):

    def center_on_screen(self):
        geo = QGuiApplication.primaryScreen().availableGeometry()
        self.move(geo.center() - self.rect().center())

    def on_tick(self):
        now = time.time()
        dt = max(0.0, min(0.05, now - self.last_t))
        self.last_t = now

        geo = QGuiApplication.primaryScreen().availableGeometry()
        floor_y = geo.y() + geo.height() - self.h

        # Simulating gravity (make sure above floor)
        if not self.dragging:
            g = 980
            # v = a * t
            self.vy += g * dt
            x, y = self.x(), self.y() + int(self.vy * dt)
            if y >= floor_y:
                y = floor_y
                self.vy = 0.0
            self.move(x, y)

        on_floor = (self.y() == floor_y)

        # Start wandering
        if (self.wander_enabled and (not self.wander) and (not self._mouse_pressed)
            and on_floor and (now >= self.next_wander_time)):
            self.wander = True
            # random left or right
            self.walk_dir = random.choice([-1, 1])
            self.walk_speed = random.uniform(80.0, 160.0)
            self.wander_end_time = now + random.uniform(2.5, 5.0)
            if random.random() < 0.3:
                self.roll_phase = random.uniform(0, math.tau)

        # Wandering: move, stop by time
        if self.wander_enabled and self.wander:
            x = self.x() + int(self.walk_dir * self.walk_speed * dt)
            left = geo.x()
            right = geo.x() + geo.width() - self.w
            if x <= left:
                x = left;  self.walk_dir = +1
            elif x >= right:
                x = right; self.walk_dir = -1
            self.move(x, floor_y)

            self.roll_phase += dt * 6.0
            if now >= self.wander_end_time or self._mouse_pressed:
                self.wander = False
                self.next_wander_time = now + random.uniform(4.0, 9.0)

        # Hands-up countdown
        if self.hands_ticks > 0:
            self.hands_ticks -= 1

        # RPS overlay countdown
        if self.rps_show_ticks > 0:
            self.rps_show_ticks -= 1
            if self.rps_show_ticks == 0:
                self.rps_last = None

        self.update()

    # Blink
    def _schedule_next_blink(self):
        self.blink_timer.start(random.randint(1800, 4200))
    def _do_blink(self):
        self.blinking = True
        QTimer.singleShot(120, self._end_blink)
    def _end_blink(self):
        self.blinking = False
        self._schedule_next_blink()

    def paintEvent(self, ev):
        p = QPainter(self)
        # Antialiasing reduce sense of pixels(if it works?)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        try:
            # Debug
            if self.debug_bg:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(245, 245, 245, 230))
                p.drawRoundedRect(0, 0, self.w, self.h, 16, 16)

            cx, cy = self.w // 2, self.h // 2 + 10
            body_color = self.col_body
            edge_color = self.col_edge
            shadow_color = QColor(0, 0, 0, 60)

            # shadow
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(shadow_color))
            p.drawEllipse(cx - 40, self.h - 18, 80, 14)

            # shake while wandering
            if self.wander_enabled and self.wander:
                angle = math.sin(self.roll_phase) * 8.0
                p.save()
                p.translate(cx, cy)
                p.rotate(angle)
                p.translate(-cx, -cy)

            # Body
            p.setBrush(QBrush(body_color))
            p.setPen(make_pen(edge_color, 3))
            p.drawEllipse(cx - 60, cy - 60, 120, 110)

            # Highlight
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(QColor(255, 255, 255, 90)))
            p.drawEllipse(cx - 30, cy - 45, 34, 20)

            # Eyes / blink
            eye_dx, eye_y = 22, cy - 16
            if self.blinking:
                p.setBrush(Qt.NoBrush)
                p.setPen(make_pen(Qt.black, 3, cap=Qt.RoundCap))
                p.drawLine(cx - eye_dx - 8, eye_y, cx - eye_dx + 8, eye_y)
                p.drawLine(cx + eye_dx - 8, eye_y, cx + eye_dx + 8, eye_y)
            else:
                p.setPen(Qt.NoPen)
                p.setBrush(Qt.black)
                p.drawEllipse(cx - eye_dx - 7, eye_y - 7, 14, 14)
                p.drawEllipse(cx + eye_dx - 7, eye_y - 7, 14, 14)
                p.setBrush(QColor(255, 255, 255, 220))
                p.drawEllipse(cx - eye_dx - 2, eye_y - 3, 4, 4)
                p.drawEllipse(cx + eye_dx - 2, eye_y - 3, 4, 4)

            # Paint mouth
            p.setPen(make_pen(Qt.black, 3, cap=Qt.RoundCap))
            p.drawArc(cx - 10, cy - 2, 20, 16, 0, -180 * 16)

            # Hands up (both arms), triggered by click
            if self.hands_ticks > 0:
                phase = (self.hands_ticks % 20) / 20.0  # up-down wobble
                arm_y = cy - 8 - int(10 * phase)
                p.setPen(make_pen(edge_color, 6, cap=Qt.RoundCap))
                # Right arm
                p.drawLine(cx + 50, arm_y, cx + 70, arm_y - 22)
                # Left arm
                p.drawLine(cx - 50, arm_y, cx - 70, arm_y - 22)

            # End rotation
            if self.wander_enabled and self.wander:
                p.restore()

            # RPS result first and wander line when actively wandering
            if self.rps_last:
                you, me, res = self.rps_last
                msg = f"You: {you}  Me: {me}\n{res}!"
                self._draw_speech(p, msg, cx)
            elif self.wander_enabled and self.wander:
                self._draw_speech(p, f"I'm your\n{self.name}.", cx)
        
        # don't know why it should end this way.
        finally:
            p.end()

    # speech bubble looks good
    def _draw_speech(self, p: QPainter, text: str, cx: int):
        w, h = 160, 70
        x = cx - w // 2
        y = 6
        bg = QColor(255, 255, 255, 230)
        border = QColor(0, 0, 0, 180)

        p.setBrush(bg)
        p.setPen(make_pen(border, 2, cap=Qt.RoundCap, join=Qt.RoundJoin))
        p.drawRoundedRect(x, y, w, h, 10, 10)

        tail = [QPointF(cx - 6, y + h), QPointF(cx + 0, y + h + 10), QPointF(cx + 8, y + h)]
        p.drawPolygon(tail)

        p.setPen(Qt.black)
        p.drawText(x + 8, y + 6, w - 16, h - 12, Qt.AlignCenter, text)

    # Game:Rock-Paper-Scissors
    def _judge_rps(self, you: str, me: str) -> str:
        beats = {"Rock": "Scissors", "Paper": "Rock", "Scissors": "Paper"}
        if you == me:
            return "Draw"
        return "You win" if beats[you] == me else "I win"

    def _start_rps(self, your_choice: str):
        bot = random.choice(["Rock", "Paper", "Scissors"])
        res = self._judge_rps(your_choice, bot)
        self.rps_last = (your_choice, bot, res)
        self.rps_show_ticks = self.RPS_SHOW_FRAMES

    def _set_palette(self, name: str):
        if name in self.palettes:
            self.palette_name = name
            body, edge = self.palettes[name]
            self.col_body = QColor(body)
            self.col_edge = QColor(edge)
            self.update()

    # Input
    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            QApplication.quit()
        elif e.key() == Qt.Key_Space:
            self.center_on_screen()
        elif e.key() == Qt.Key_F2:
            self.debug_bg = not self.debug_bg
            self.update()
        elif e.key() == Qt.Key_F3:
            self._toggle_wander()

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            # record press, don't start dragging yet
            self._mouse_pressed = True
            self._press_pos = e.globalPosition().toPoint()
            self._press_time = time.time()
            # preset offset for drag
            self.drag_off = self._press_pos - self.frameGeometry().topLeft()
        elif e.button() == Qt.RightButton:
            self._show_menu(e.globalPosition().toPoint())

    def mouseMoveEvent(self, e):
        if self._mouse_pressed:
            cur = e.globalPosition().toPoint()
            dx = cur.x() - self._press_pos.x()
            dy = cur.y() - self._press_pos.y()
            if (not self.dragging) and (abs(dx) + abs(dy) > self._click_threshold_px):
                # start drag
                self.dragging = True
                self.vy = 0.0
            if self.dragging:
                self.move(cur - self.drag_off)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton:
            cur = e.globalPosition().toPoint()
            dt = time.time() - self._press_time
            dist = abs(cur.x() - self._press_pos.x()) + abs(cur.y() - self._press_pos.y())
            clicked = (not self.dragging) and (dist <= self._click_threshold_px) and (dt <= self._click_threshold_s)
            # reset press/drag flags
            self._mouse_pressed = False
            self.dragging = False
            if clicked:
                # trigger hands-up
                # hands will put up longer if ticks larger
                self.hands_ticks = 30

    def mouseDoubleClickEvent(self, e):
        pass

    def _toggle_wander(self):
        self.wander_enabled = not self.wander_enabled
        if not self.wander_enabled and self.wander:
            self.wander = False
            self.roll_phase = 0.0

    def _show_menu(self, global_pos):
        m = QMenu(self)
        # act_top = m.addAction("Toggle Always On Top")
        act_center = m.addAction("Center")

        # Wander toggle
        m.addSeparator()
        act_wander = m.addAction("Wander Mode")
        act_wander.setCheckable(True)
        act_wander.setChecked(self.wander_enabled)


        # Change color
        colors = m.addMenu("Body Color")
        acts = {}
        for name in ["Original", "BlueSky", "SunnyYellow"]:
            a = colors.addAction(name)
            a.setCheckable(True)
            a.setChecked(self.palette_name == name)
            acts[name] = a

        colors.addSeparator()

        # Game:PSR submenu
        m.addSeparator()
        rps = m.addMenu("Play Paper-Scissors-Rock")
        act_r = rps.addAction("Rock")
        act_p = rps.addAction("Paper")
        act_s = rps.addAction("Scissors")

        m.addSeparator()
        act_quit = m.addAction("Quit")

        game_chosen = m.exec(global_pos)

        if game_chosen == act_center:
            self.center_on_screen()
        elif game_chosen == act_quit:
            QApplication.quit()
        elif game_chosen == act_wander:
            self._toggle_wander()
        elif game_chosen in (act_r, act_p, act_s):
            you = "Rock" if game_chosen == act_r else ("Paper" if game_chosen == act_p else "Scissors")
            self._start_rps(you)

        elif game_chosen in acts.values():    

        # find which palette was clicked
            for name, act in acts.items():
                if game_chosen == act:
                    self._set_palette(name)
                    break

    