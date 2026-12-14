# coding=utf-8
import weakref

from PyQt6 import QtCore, QtWidgets, sip

from warframeAlert.services.translationService import translate
from warframeAlert.utils import timeUtils, commonUtils
from warframeAlert.utils.logUtils import LogHandler


class Countdown(QtCore.QObject):
    TimeOut = QtCore.pyqtSignal()
    time = 0
    instances: weakref.WeakSet = weakref.WeakSet()
    timer: QtCore.QTimer = None

    def __init__(self, *name) -> None:
        QtCore.QObject.__init__(self)
        self.stop = 1
        if name:
            self.name = name[0]
        else:
            self.name = ""
        self.TimeLab = QtWidgets.QLabel(self.name)

    @classmethod
    def tick(cls) -> None:
        for countdown in list(cls.instances):
            countdown.update_label()

    def start(self) -> None:
        self.stop = 0
        Countdown.instances.add(self)
        if (Countdown.timer is None):
            Countdown.timer = QtCore.QTimer()
            Countdown.timer.timeout.connect(Countdown.tick)
            Countdown.timer.start(1000)
        if (self.get_remaining_time() >= 0):
            self.update_label()

    def get_remaining_time(self) -> int:
        return int(self.time) - int(timeUtils.get_local_time())

    def update_label(self) -> None:
        if (self.stop or sip.isdeleted(self.TimeLab)):
            return
        end_time = self.get_remaining_time()
        try:
            self.calculate_time(end_time)
        except Exception as er:
            commonUtils.print_traceback(translate("countdown", "countdown_error") + ":\n" + str(end_time))
            LogHandler.err(translate("countdown", "countdown_error") + " " + str(end_time))
            LogHandler.err(str(er))
            self.stop = 1
            self.TimeLab.setText(self.name + translate("countdown", "Error"))

    def get_time(self) -> int:
        return self.time

    def calculate_time(self, end_time: int) -> None:
        if (end_time < 0):
            calculated_end_timer = translate("timeUtils", "Timed Out")
            self.TimeLab.setText(self.name + " " + str(calculated_end_timer))
            self.stop = 1
            self.TimeOut.emit()
        else:
            calculated_end_timer = timeUtils.get_alert_time(end_time)
            self.TimeLab.setText(self.name + " " + calculated_end_timer)

    def set_name(self, name: str) -> None:
        self.name = name

    def set_countdown(self, timer: int) -> None:
        self.time = int(timer)

    def set_alignment(self, alignment: QtCore.Qt.AlignmentFlag) -> None:
        self.TimeLab.setAlignment(alignment)

    def set_tooltip(self, text: str) -> None:
        self.TimeLab.setToolTip(text)

    def start_timer(self) -> None:
        self.stop = 0

    def stop_timer(self) -> None:
        self.stop = 1

    def hide(self) -> None:
        self.TimeLab.hide()
