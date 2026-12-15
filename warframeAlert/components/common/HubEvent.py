# coding=utf-8
from PyQt6 import QtWidgets, QtGui, QtCore

from warframeAlert.components.common.Countdown import Countdown
from warframeAlert.constants.warframeTypes import HubEventData
from warframeAlert.services.translationService import translate
from warframeAlert.utils import timeUtils
from warframeAlert.utils.gameTranslationUtils import get_node


class HubEvent():

    def __init__(self) -> None:
        font = QtGui.QFont()
        font.setBold(True)

        self.HubName = QtWidgets.QLabel("N/D")
        self.HubInitLab = QtWidgets.QLabel(translate("hubEvent", "start"))
        self.HubInit = QtWidgets.QLabel("N/D")
        self.HubEndLab = QtWidgets.QLabel(translate("hubEvent", "end"))
        self.HubEnd = Countdown()
        self.HubNodeLab = QtWidgets.QLabel(translate("hubEvent", "node") + ": ")
        self.HubNode = QtWidgets.QLabel("N/D")
        self.HubCinematicLab = QtWidgets.QLabel(translate("hubEvent", "cinematic") + ": ")
        self.HubCinematic = QtWidgets.QLabel("N/D")
        self.HubCycleLab = QtWidgets.QLabel(translate("hubEvent", "cycle") + ": ")
        self.HubCycle = QtWidgets.QLabel("N/D")
        self.HubRepeatCycleLab = QtWidgets.QLabel(translate("hubEvent", "repeatCycle") + ": ")
        self.HubRepeatCycle = QtWidgets.QLabel("N/D")
        self.HubTransmissionLab = QtWidgets.QLabel(translate("hubEvent", "transmission") + ": ")
        self.HubTransmission = QtWidgets.QLabel("N/D")

        self.HubName.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        self.HubName.setFont(font)

        self.HubFrame = QtWidgets.QFrame()
        self.HubFrame.setObjectName("hubCard")
        self.HubBox = QtWidgets.QVBoxLayout(self.HubFrame)
        self.HubBox.setContentsMargins(0, 0, 0, 0)

        hub_h_box1 = QtWidgets.QHBoxLayout()
        hub_h_box2 = QtWidgets.QHBoxLayout()
        hub_h_box3 = QtWidgets.QHBoxLayout()
        hub_h_box4 = QtWidgets.QHBoxLayout()

        hub_h_box1.addWidget(self.HubInitLab)
        hub_h_box1.addWidget(self.HubInit)
        hub_h_box1.addWidget(self.HubEndLab)
        hub_h_box1.addWidget(self.HubEnd.TimeLab)

        hub_h_box2.addWidget(self.HubNodeLab)
        hub_h_box2.addWidget(self.HubNode)
        hub_h_box2.addWidget(self.HubCinematicLab)
        hub_h_box2.addWidget(self.HubCinematic)

        hub_h_box3.addWidget(self.HubCycleLab)
        hub_h_box3.addWidget(self.HubCycle)
        hub_h_box3.addWidget(self.HubRepeatCycleLab)
        hub_h_box3.addWidget(self.HubRepeatCycle)

        hub_h_box4.addWidget(self.HubTransmissionLab)
        hub_h_box4.addWidget(self.HubTransmission)
        hub_h_box4.addStretch(1)

        self.HubBox.addWidget(self.HubName)
        self.HubBox.addLayout(hub_h_box1)
        self.HubBox.addLayout(hub_h_box2)
        self.HubBox.addLayout(hub_h_box3)
        self.HubBox.addLayout(hub_h_box4)
        self.HubEnd.TimeOut.connect(self.hide)

    def enable_border(self) -> None:
        self.HubFrame.setStyleSheet("QFrame#hubCard { border: 1px solid #6b6b6b; border-radius: 6px; }")
        self.HubBox.setContentsMargins(8, 8, 8, 8)

    def set_hub_event_data(self, init: str, end: str, tag: str, node: tuple[str, str],
                           cinematic: str, interval: int | None, cycle: int | None, transmission: str) -> None:
        self.HubInit.setText(init)
        self.HubName.setText(tag)
        self.HubNode.setText(node[0] + " " + node[1])
        self.HubCinematic.setText(cinematic)
        seconds = " " + translate("hubEvent", "seconds")
        self.HubRepeatCycle.setText(str(interval) + seconds)
        self.HubCycle.setText(str(cycle) + seconds)
        self.HubTransmission.setText(transmission)
        for visible, widgets in ((interval is not None, (self.HubRepeatCycleLab, self.HubRepeatCycle)),
                                 (cycle is not None, (self.HubCycleLab, self.HubCycle)),
                                 (transmission != "", (self.HubTransmissionLab, self.HubTransmission))):
            for widget in widgets:
                widget.setVisible(visible)

        self.HubEnd.set_countdown(end[:10])
        self.HubEnd.start()

    def set_hub_name(self, name: str) -> None:
        self.HubName.setText(name)

    def get_name(self) -> str:
        return self.HubName.text()

    def remove(self) -> None:
        self.HubEnd.stop_timer()
        self.HubFrame.hide()
        self.HubFrame.setParent(None)

    def hide(self) -> None:
        self.HubFrame.hide()

    def is_expired(self) -> bool:
        return (int(self.HubEnd.get_time()) - int(timeUtils.get_local_time())) < 0


def create_hub_event(hub: HubEventData) -> HubEvent:
    now = int(timeUtils.get_local_time())
    try:
        init = timeUtils.get_time(hub['Activation']['$date']['$numberLong'])
    except KeyError:
        init = timeUtils.get_time(str(now * 1000))
    try:
        end = hub['Expiry']['$date']['$numberLong']
    except KeyError:
        end = str((now + 3600) * 1000)
    try:
        node = get_node(hub['Node'])
    except KeyError:
        node = (translate("hubEvent", "none"), "")
    cinematic = hub.get('CinematicTag', translate("hubEvent", "none"))
    tag = hub.get('Tag', translate("hubEvent", "eventNoName"))
    transmissions = hub.get('Transmissions', [])
    if ('Transmission' in hub):
        transmissions = transmissions + [hub['Transmission']]

    temp = HubEvent()
    temp.set_hub_event_data(init, end, tag, node, cinematic, hub.get('RepeatInterval'), hub.get('CycleFrequency'),
                            "\n".join(transmissions))
    return temp
