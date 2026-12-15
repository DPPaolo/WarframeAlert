# coding=utf-8
from PyQt6 import QtWidgets

from warframeAlert.components.common.Countdown import Countdown
from warframeAlert.components.common.Invasion import get_invasion_color
from warframeAlert.services.translationService import translate
from warframeAlert.utils import timeUtils
from warframeAlert.utils.commonUtils import get_last_item_with_backslash, bool_to_yes_no


class InvasionNode():

    def __init__(self, node_id: str) -> None:
        self.node_id = node_id
        self.data = None
        self.expiry = None
        self.OccDesc = QtWidgets.QLabel(translate("invasionNode", "occupationDesc"))
        self.OccFaz = QtWidgets.QLabel("N/D")
        self.OccDescPlan = QtWidgets.QLabel(translate("invasionNode", "occupationNode") + " :")
        self.OccPlan = QtWidgets.QLabel("N/D")
        self.OccDescTime = QtWidgets.QLabel(translate("invasionNode", "occupationTimer"))
        self.OccTime = Countdown()

        self.InvasionNodeBox1 = QtWidgets.QHBoxLayout()
        self.InvasionNodeBox2 = QtWidgets.QHBoxLayout()

        self.InvasionNodeBox = QtWidgets.QVBoxLayout()

        self.InvasionNodeBox1.addWidget(self.OccDesc)
        self.InvasionNodeBox1.addWidget(self.OccFaz)

        self.InvasionNodeBox2.addWidget(self.OccDescPlan)
        self.InvasionNodeBox2.addWidget(self.OccPlan)
        self.InvasionNodeBox2.addWidget(self.OccDescTime)
        self.InvasionNodeBox2.addWidget(self.OccTime.TimeLab)

        self.InvasionNodeBox.addLayout(self.InvasionNodeBox1)
        self.InvasionNodeBox.addLayout(self.InvasionNodeBox2)
        self.InvasionNodeBox.setContentsMargins(8, 6, 8, 6)

        self.InvasionNodeFrame = QtWidgets.QFrame()
        self.InvasionNodeFrame.setObjectName("invasionNodeFrame")
        self.InvasionNodeFrame.setStyleSheet(
            "QFrame#invasionNodeFrame { border: 1px solid #6b6b6b; border-radius: 6px; }")
        self.InvasionNodeFrame.setSizePolicy(QtWidgets.QSizePolicy.Policy.Preferred, QtWidgets.QSizePolicy.Policy.Maximum)
        self.InvasionNodeFrame.setLayout(self.InvasionNodeBox)

        self.OccTime.TimeOut.connect(self.remove)

    def get_node_id(self) -> str:
        return self.node_id

    def is_expired(self) -> bool:
        if (self.expiry is None):
            return False
        return (int(self.expiry[:10]) - int(timeUtils.get_local_time())) < 0

    def set_invasion_node_data(self, faction: str, node: tuple[str, str], time: str | None) -> None:
        self.OccFaz.setText(faction)
        self.OccFaz.setStyleSheet(get_invasion_color(faction))
        self.OccPlan.setText(node[0] + " " + node[1])
        self.expiry = time
        if (time is None):
            self.OccDescTime.hide()
            self.OccTime.hide()
        else:
            self.OccTime.set_countdown(time[:10])
            self.OccTime.start()

    def get_sort_key(self) -> tuple:
        return (self.expiry is None, int(self.expiry[:10]) if self.expiry is not None else 0)

    def set_node_details(self, data: dict) -> None:
        lines = []
        if ('Activation' in data):
            lines.append(translate("invasionNode", "occupationStart") + ": " +
                         timeUtils.get_time(data['Activation']['$date']['$numberLong']))
        enemies = [get_last_item_with_backslash(data[key]) for key in ('EnemySpec', 'ExtraEnemySpec') if data.get(key)]
        if (enemies):
            lines.append(translate("invasionNode", "occupationEnemies") + ": " + ", ".join(enemies))
        encounters = [get_last_item_with_backslash(item) for item in data.get('CustomNpcEncounters', [])]
        if (encounters):
            lines.append(translate("invasionNode", "occupationEncounters") + ": " + ", ".join(encounters))
        if (data.get('LevelOverride')):
            lines.append(translate("invasionNode", "occupationLevel") + ": " + get_last_item_with_backslash(data['LevelOverride']))
        if ('Hide' in data):
            lines.append(translate("invasionNode", "occupationHidden") + ": " + bool_to_yes_no(data['Hide']))
        self.InvasionNodeFrame.setToolTip("\n".join(lines))

    def remove(self) -> None:
        self.OccTime.stop_timer()
        self.InvasionNodeFrame.hide()
        self.InvasionNodeFrame.setParent(None)
