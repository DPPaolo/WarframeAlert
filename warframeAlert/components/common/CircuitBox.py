# coding=utf-8
from PyQt6 import QtGui, QtWidgets, QtCore

from warframeAlert.components.common.Countdown import Countdown
from warframeAlert.constants.warframeTypes import EndlessXpScheduleData
from warframeAlert.services.translationService import translate
from warframeAlert.utils import timeUtils


class CircuitBox():

    def __init__(self) -> None:
        self.Font = QtGui.QFont()
        self.Font.setBold(True)

        self.StandardCircuitTitle = QtWidgets.QLabel(translate("circuitBox", "circuitTitle"))
        self.SteelPathCircuitTitle = QtWidgets.QLabel(translate("circuitBox", "steelPathCircuitTitle"))

        self.StandardCircuitTitle.setFont(self.Font)
        self.SteelPathCircuitTitle.setFont(self.Font)

        self.warframe_labels = []
        self.weapon_labels = []
        self.CircuitTime = Countdown()
        self.CircuitTime.set_alignment(QtCore.Qt.AlignmentFlag.AlignRight)

        self.WarframeFrame, self.WarframeGrid = create_frame(self.StandardCircuitTitle)
        self.WeaponFrame, self.WeaponGrid = create_frame(self.SteelPathCircuitTitle)

        self.CircuitGrid = QtWidgets.QGridLayout()
        self.CircuitGrid.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)
        self.CircuitGrid.addWidget(self.CircuitTime.TimeLab, 0, 0)
        self.CircuitGrid.addWidget(self.WarframeFrame, 1, 0)
        self.CircuitGrid.addWidget(self.WeaponFrame, 2, 0)

        self.circuit_not_available()

    def set_circuit_data(self, data: EndlessXpScheduleData) -> None:
        choices = {elem['Category']: elem['Choices'] for elem in data['CategoryChoices']}
        self.show_choices(choices.get("EXC_NORMAL") or ["N/D"], choices.get("EXC_HARD") or ["N/D"])

        init = data['Activation']['$date']['$numberLong']
        self.CircuitTime.set_name(translate("circuitBox", "changesIn"))
        self.CircuitTime.set_countdown(data['Expiry']['$date']['$numberLong'][:10])
        self.CircuitTime.set_tooltip(translate("circuitBox", "start") + ": " + timeUtils.get_time(init))
        self.CircuitTime.TimeLab.setHidden(False)
        self.CircuitTime.start()

    def circuit_not_available(self) -> None:
        self.CircuitTime.stop_timer()
        self.CircuitTime.hide()
        self.show_choices(["N/D"], ["N/D"])

    def show_choices(self, warframes: list, weapons: list) -> None:
        self.warframe_labels = fill_grid(self.WarframeGrid, self.warframe_labels, warframes)
        self.weapon_labels = fill_grid(self.WeaponGrid, self.weapon_labels, weapons)


def create_frame(title: QtWidgets.QLabel) -> tuple[QtWidgets.QFrame, QtWidgets.QGridLayout]:
    frame = QtWidgets.QFrame()
    frame.setObjectName("circuitCard")
    frame.setStyleSheet("QFrame#circuitCard { border: 1px solid #6b6b6b; border-radius: 6px; }")
    grid = QtWidgets.QGridLayout(frame)
    for column in range(0, 3):
        grid.setColumnStretch(column, 1)
    grid.addWidget(title, 0, 0, 1, 3)
    return frame, grid


def fill_grid(grid: QtWidgets.QGridLayout, old_labels: list, names: list) -> list:
    for label in old_labels:
        grid.removeWidget(label)
        label.hide()
        label.setParent(None)
    labels = [QtWidgets.QLabel(name) for name in names]
    for i in range(0, len(labels)):
        grid.addWidget(labels[i], 1 + i // 3, i % 3)
    return labels
