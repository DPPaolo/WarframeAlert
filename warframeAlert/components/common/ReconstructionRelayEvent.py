# coding=utf-8
from typing import List, Tuple

from PyQt6 import QtWidgets, QtCore

from warframeAlert.components.common.EmptySpace import EmptySpace
from warframeAlert.components.common.Event import Event
from warframeAlert.constants.warframeTypes import ConstructionProject
from warframeAlert.services.translationService import translate
from warframeAlert.utils.gameTranslationUtils import get_region, get_node, get_task_type


def get_reconstruction_task(name: str, cons_relay: List[ConstructionProject]) -> List[Tuple[str, int]]:
    task = []
    for data in cons_relay:
        tag = data['Tag']
        if (tag == name):
            for tasks in data['Tasks']:
                task.append(get_task_type(tasks))
    return task


class ReconstructionRelayEvent(Event):
    def __init__(self, event_id: str) -> None:
        super().__init__(event_id)

        self.TARelayNode = QtWidgets.QLabel("N/D")
        self.TARelayNode.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)

        self.TAListRegion = QtWidgets.QLabel(translate("reconstructionEvent", "resourcePlanet") + ":")
        self.TAListRegion.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)

        self.TARegions: List[QtWidgets.QLabel] = []
        self.TATasks: List[QtWidgets.QLabel] = []

        self.TAReconstructionBox = QtWidgets.QVBoxLayout()
        self.TAReconstructionHBox = QtWidgets.QHBoxLayout()

        self.TAReconstructionBox.addWidget(self.TARelayNode)
        self.TAReconstructionBox.addLayout(EmptySpace().SpaceBox)
        self.TAReconstructionBox.addWidget(self.TAListRegion)
        self.TAReconstructionBox.addLayout(self.TAReconstructionHBox)
        self.TAReconstructionBox.addLayout(EmptySpace().SpaceBox)

        self.TADescVBox.addLayout(self.TAReconstructionBox)

    def add_relay_reconstruction(self, regions: List[int], node: str, task: List[Tuple[str, int]]) -> None:
        node = get_node(node)
        self.TARelayNode.setText(translate("reconstructionEvent", "reconstructionNode") + " " + node[0] + " " + node[1])
        for region in regions:
            label = QtWidgets.QLabel(get_region(region))
            label.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
            self.TAReconstructionHBox.addWidget(label)
            self.TARegions.append(label)
        for name, quantity in task:
            label = QtWidgets.QLabel(str(quantity) + "x " + name)
            label.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
            self.TAReconstructionBox.addWidget(label)
            self.TATasks.append(label)

    def hide(self) -> None:
        super().hide()
        self.TARelayNode.hide()
        self.TAListRegion.hide()
        for label in self.TARegions + self.TATasks:
            label.hide()
