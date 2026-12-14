# coding=utf-8
from PyQt6 import QtGui, QtWidgets, QtCore

from warframeAlert.components.common.Countdown import Countdown
from warframeAlert.services.translationService import translate
from warframeAlert.utils import timeUtils


class FissureBox():

    def __init__(self, fissure_id: str, seed: int) -> None:
        # Label
        self.Font = QtGui.QFont()
        self.Font.setBold(True)

        self.FisNode = QtWidgets.QLabel("N/D")
        self.FisPlan = QtWidgets.QLabel("N/D")
        self.FisMis = QtWidgets.QLabel("N/D")
        self.FisFaction = QtWidgets.QLabel("")
        self.FisTier = QtWidgets.QLabel("N/D")
        self.FisTime = Countdown()
        self.fissure_id = fissure_id
        self.seed = seed
        self.region = ""

        self.FisTier.setAlignment(QtCore.Qt.AlignmentFlag.AlignRight)

        self.FisMis.setFont(self.Font)
        self.FisTier.setFont(self.Font)

        self.widgets = [self.FisNode, self.FisPlan, self.FisMis, self.FisFaction, self.FisTime.TimeLab, self.FisTier]
        self.tier_number = 0
        self.init = 0
        self.end = 0

        self.FisTime.TimeOut.connect(self.on_timeout)

    def set_fissure_data(self, node: str, planet: str, mission: str, init: int, end: int,
                         tier: str, region: str) -> None:
        self.region = region
        self.init = int(init[:10])
        self.end = int(end[:10])
        self.FisNode.setText(node)
        self.FisPlan.setText(planet)
        self.FisMis.setText(mission)
        self.FisTier.setText(tier)

        self.FisTime.set_tooltip(translate("fissureBox", "fissureStart") + " " + timeUtils.get_time(init[:10]))
        if (self.is_upcoming()):
            self.FisTime.set_name(translate("fissureBox", "startsIn"))
            self.FisTime.set_countdown(self.init)
        else:
            self.FisTime.set_countdown(self.end)
        self.FisTime.start()

    def set_faction(self, faction: str) -> None:
        self.FisFaction.setText(faction)

    def is_upcoming(self) -> bool:
        return self.init > int(timeUtils.get_local_time())

    def on_timeout(self) -> None:
        if (self.is_expired()):
            self.hide()
        else:
            self.FisTime.set_name("")
            self.FisTime.set_countdown(self.end)
            self.FisTime.start()

    def get_fissure_id(self) -> str:
        return self.fissure_id

    def get_title(self) -> str:
        return translate("fissureBox", "newFissure") + " " + self.FisTier.text()

    def to_string(self) -> str:
        return self.FisNode.text() + " " + self.FisPlan.text() + "\n" + self.FisMis.text()

    def is_expired(self) -> bool:
        return self.end - int(timeUtils.get_local_time()) < 0

    def hide(self) -> None:
        for widget in self.widgets:
            widget.hide()
