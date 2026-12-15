# coding=utf-8
from PyQt6 import QtWidgets, QtCore, QtGui

from warframeAlert.components.common.Invasion import Invasion
from warframeAlert.components.common.InvasionNode import InvasionNode
from warframeAlert.constants.warframeTypes import ProjectPoints, NodeOverrides, Invasions
from warframeAlert.services.notificationService import NotificationService
from warframeAlert.services.optionHandlerService import OptionsHandler
from warframeAlert.services.translationService import translate
from warframeAlert.utils import commonUtils, timeUtils
from warframeAlert.utils.commonUtils import create_pixmap
from warframeAlert.utils.gameTranslationUtils import get_node, get_faction, get_invasion_loc_tag
from warframeAlert.utils.logUtils import LogHandler
from warframeAlert.utils.warframeUtils import parse_reward


class InvasionWidgetTab():

    def __init__(self) -> None:
        self.InvasionWidget = QtWidgets.QWidget()

        self.alerts = {'Invasions': {'Grineer': [], 'Corpus': [], 'Infested': []}, 'NodeOverrides': []}

        self.InvGrineerWidget = QtWidgets.QWidget()
        self.InvCorpusWidget = QtWidgets.QWidget()
        self.InvInfestedWidget = QtWidgets.QWidget()
        self.InvOccWidget = QtWidgets.QWidget()

        self.gridGInv = QtWidgets.QGridLayout()
        self.gridCInv = QtWidgets.QGridLayout()
        self.gridIInv = QtWidgets.QGridLayout()
        self.gridOccInv = QtWidgets.QGridLayout()

        self.InvTabber = QtWidgets.QTabWidget()

        self.NoInvG = QtWidgets.QLabel(translate("invasionWidget", "NoGrineerInvasion"))
        self.NoInvC = QtWidgets.QLabel(translate("invasionWidget", "NoCorpusInvasion"))
        self.NoInvI = QtWidgets.QLabel(translate("invasionWidget", "NoInfestedInvasion"))
        self.NoInvOcc = QtWidgets.QLabel(translate("invasionWidget", "NoNodeOccupied"))

        self.invasion_grids = {'Grineer': self.gridGInv, 'Corpus': self.gridCInv, 'Infested': self.gridIInv}
        self.invasion_labels = {'Grineer': self.NoInvG, 'Corpus': self.NoInvC, 'Infested': self.NoInvI}

        self.gridGInv.addWidget(self.NoInvG, 0, 0)
        self.gridCInv.addWidget(self.NoInvC, 0, 0)
        self.gridIInv.addWidget(self.NoInvI, 0, 0)
        self.gridOccInv.addWidget(self.NoInvOcc, 0, 0)

        self.FomorianLabel = QtWidgets.QLabel(translate("invasionWidget", "fomorian") + " :")
        self.RazorLabel = QtWidgets.QLabel(translate("invasionWidget", "razorback") + " :")
        self.FomorianPer = QtWidgets.QProgressBar(self.InvasionWidget)
        self.RazorbackPer = QtWidgets.QProgressBar(self.InvasionWidget)
        self.FomorianPer.setMaximum(100)
        self.RazorbackPer.setMaximum(100)

        self.InvScrollBarG = QtWidgets.QScrollArea()
        self.InvScrollBarC = QtWidgets.QScrollArea()
        self.InvScrollBarI = QtWidgets.QScrollArea()
        self.InvScrollBarO = QtWidgets.QScrollArea()

        self.InvScrollBarG.setWidgetResizable(True)
        self.InvScrollBarC.setWidgetResizable(True)
        self.InvScrollBarI.setWidgetResizable(True)
        self.InvScrollBarO.setWidgetResizable(True)
        self.InvScrollBarG.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.InvScrollBarC.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.InvScrollBarI.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.InvScrollBarO.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self.InvScrollBarG.setBackgroundRole(QtGui.QPalette.ColorRole.NoRole)
        self.InvScrollBarC.setBackgroundRole(QtGui.QPalette.ColorRole.NoRole)
        self.InvScrollBarI.setBackgroundRole(QtGui.QPalette.ColorRole.NoRole)
        self.InvScrollBarO.setBackgroundRole(QtGui.QPalette.ColorRole.NoRole)

        self.InvGrineerWidget.setLayout(self.gridGInv)
        self.InvCorpusWidget.setLayout(self.gridCInv)
        self.InvInfestedWidget.setLayout(self.gridIInv)
        self.InvOccWidget.setLayout(self.gridOccInv)

        self.InvScrollBarG.setWidget(self.InvGrineerWidget)
        self.InvScrollBarC.setWidget(self.InvCorpusWidget)
        self.InvScrollBarI.setWidget(self.InvInfestedWidget)
        self.InvScrollBarO.setWidget(self.InvOccWidget)

        self.InvTabber.insertTab(0, self.InvScrollBarG, translate("invasionWidget", "GrineerInvasion"))
        self.InvTabber.insertTab(1, self.InvScrollBarC, translate("invasionWidget", "CorpusInvasion"))
        self.InvTabber.insertTab(2, self.InvScrollBarI, translate("invasionWidget", "InfestedInvasion"))
        self.InvTabber.insertTab(3, self.InvScrollBarO, translate("invasionWidget", "OccupiedNode"))

        self.gridInv2 = QtWidgets.QGridLayout(self.InvasionWidget)
        self.gridInv2.addWidget(self.FomorianLabel, 0, 0)
        self.gridInv2.addWidget(self.FomorianPer, 0, 1)
        self.gridInv2.addWidget(self.RazorLabel, 0, 2)
        self.gridInv2.addWidget(self.RazorbackPer, 0, 3)
        self.gridInv2.addWidget(self.InvTabber, 1, 0, 1, 4)
        self.gridInv2.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)

        self.gridGInv.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)
        self.gridCInv.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)
        self.gridIInv.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)
        self.gridOccInv.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)

        self.InvasionWidget.setLayout(self.gridInv2)

    def get_widget(self) -> QtWidgets.QWidget:
        return self.InvasionWidget

    def update_tab(self) -> None:
        index = self.InvTabber.indexOf(self.InvScrollBarO)
        if (len(self.alerts['NodeOverrides']) > 0):
            if (index == -1):
                self.InvTabber.insertTab(3, self.InvScrollBarO, translate("invasionWidget", "OccupiedNode"))
        elif (index != -1):
            self.InvTabber.removeTab(index)

    def update_invasion(self, data: Invasions) -> None:
        if (OptionsHandler.get_option("Tab/Invasion") == 1):
            try:
                self.parse_invasion(data)
            except Exception as er:
                LogHandler.err(translate("invasionWidget", "invasionUpdateError") + ": " + str(er))
                commonUtils.print_traceback(translate("invasionWidget", "invasionUpdateError") + ": " + str(er))
                self.reset_invasion()
        else:
            self.reset_invasion()

    def parse_invasion(self, data: Invasions) -> None:
        seen = set()
        new_invasions = []
        for invasion in data:
            try:
                seen.add(invasion['_id']['$oid'])
                created = self.parse_single_invasion(invasion)
            except Exception as er:
                LogHandler.err(translate("invasionWidget", "invasionUpdateError") + ": " + repr(er))
                continue
            if (created is not None):
                new_invasions.append(created)

        for faction, boxes in self.alerts['Invasions'].items():
            kept = []
            for box in boxes:
                if (box.get_invasion_id() in seen and not box.is_completed()):
                    kept.append(box)
                else:
                    self.invasion_grids[faction].removeWidget(box.InvasionFrame)
                    box.remove()
            self.alerts['Invasions'][faction] = kept

        for faction, box in new_invasions:
            self.alerts['Invasions'][faction].append(box)
        self.layout_invasions()
        for faction, box in new_invasions:
            NotificationService.send_notification(box.get_title(), box.to_string(), create_pixmap(box.get_image()))

    def parse_single_invasion(self, invasion: Invasion) -> tuple[str, Invasion] | None:
        invasion_id = invasion['_id']['$oid']
        completed = invasion.get('Completed', False)
        attacker_faction = get_faction(invasion['AttackerMissionInfo']['faction'])
        defender_faction = get_faction(invasion['DefenderMissionInfo']['faction'])
        if (defender_faction not in self.alerts['Invasions']):
            raise KeyError(defender_faction)
        percentage = [invasion['Count'], invasion['Goal'], 1 if defender_faction == "Infested" else 0]

        for inv in self.alerts['Invasions'][defender_faction]:
            if (inv.get_invasion_id() == invasion_id):
                inv.set_invasion_perc(percentage)
                inv.set_completed(completed)
                return None

        if (completed):
            return None

        temp = Invasion(invasion_id, invasion.get("ChainID", {}).get("$oid", ""))
        node, planet = get_node(invasion['Node'])
        loc_tag = get_invasion_loc_tag(invasion['LocTag'])
        attacker_reward_item = get_first_reward_item(invasion['AttackerReward'])
        attacker_reward = parse_reward(invasion['AttackerReward']) if invasion['AttackerReward'] else ""
        defender_reward_item = get_first_reward_item(invasion['DefenderReward'])
        defender_reward = parse_reward(invasion['DefenderReward']) if invasion['DefenderReward'] else ""

        temp.set_invasion_data(node, planet, attacker_faction, defender_faction)
        temp.set_invasion_info(invasion['Activation']['$date']['$numberLong'], loc_tag, percentage)
        temp.set_invasion_reward(attacker_reward, defender_reward, attacker_reward_item, defender_reward_item)
        return defender_faction, temp

    def layout_invasions(self) -> None:
        for faction, boxes in self.alerts['Invasions'].items():
            grid = self.invasion_grids[faction]
            boxes.sort(key=lambda item: item.remaining)
            for box in boxes:
                grid.removeWidget(box.InvasionFrame)
            for index, box in enumerate(boxes):
                grid.addWidget(box.InvasionFrame, index + 1, 0)
            self.invasion_labels[faction].setVisible(len(boxes) == 0)

    def reset_invasion(self) -> None:
        for faction, boxes in self.alerts['Invasions'].items():
            for box in boxes:
                self.invasion_grids[faction].removeWidget(box.InvasionFrame)
                box.remove()
            self.alerts['Invasions'][faction] = []
        self.layout_invasions()

    def update_node_override(self, data: NodeOverrides) -> None:
        if (OptionsHandler.get_option("Tab/Invasion") == 1):
            try:
                self.parse_node_override(data)
            except Exception as er:
                LogHandler.err(translate("invasionWidget", "nodeOverrideUpdateError") + ": " + str(er))
                commonUtils.print_traceback(translate("invasionWidget", "nodeOverrideUpdateError") + ": " + str(er))
                self.reset_invasion_node()
        else:
            self.reset_invasion_node()

    def parse_node_override(self, data: NodeOverrides) -> None:
        now = int(timeUtils.get_local_time())
        current = {}
        for node_override in data:
            try:
                if ('Faction' not in node_override):
                    continue
                expiry = get_node_override_expiry(node_override)
                if (expiry is not None and int(expiry[:10]) <= now):
                    continue
                current[node_override['_id']['$oid']] = node_override
            except Exception as er:
                LogHandler.err(translate("invasionWidget", "nodeOverrideUpdateError") + ": " + repr(er))

        kept = []
        for box in self.alerts['NodeOverrides']:
            if (current.get(box.get_node_id()) == box.data and not box.is_expired()):
                kept.append(box)
            else:
                self.gridOccInv.removeWidget(box.InvasionNodeFrame)
                box.remove()
        known = {box.get_node_id() for box in kept}

        for node_id, node_override in current.items():
            if (node_id in known):
                continue
            try:
                box = InvasionNode(node_id)
                box.set_invasion_node_data(get_faction(node_override['Faction']), get_node(node_override['Node']),
                                           get_node_override_expiry(node_override))
                box.data = node_override
                box.set_node_details(node_override)
            except Exception as er:
                LogHandler.err(translate("invasionWidget", "nodeOverrideUpdateError") + ": " + repr(er))
                continue
            kept.append(box)

        kept.sort(key=lambda item: item.get_sort_key())
        self.alerts['NodeOverrides'] = kept
        self.layout_invasion_node()

    def layout_invasion_node(self) -> None:
        for box in self.alerts['NodeOverrides']:
            self.gridOccInv.removeWidget(box.InvasionNodeFrame)
        for index, box in enumerate(self.alerts['NodeOverrides']):
            self.gridOccInv.addWidget(box.InvasionNodeFrame, index + 1, 0)
        self.NoInvOcc.setVisible(len(self.alerts['NodeOverrides']) == 0)

    def reset_invasion_node(self) -> None:
        for box in self.alerts['NodeOverrides']:
            self.gridOccInv.removeWidget(box.InvasionNodeFrame)
            box.remove()
        self.alerts['NodeOverrides'] = []
        self.layout_invasion_node()

    def update_invasion_project(self, data: ProjectPoints) -> None:
        if (OptionsHandler.get_option("Tab/Invasion") == 1):
            try:
                self.parse_invasion_project(data)
            except Exception as er:
                LogHandler.err(translate("invasionWidget", "invasionProjectUpdateError") + ": " + str(er))
                commonUtils.print_traceback(translate("invasionWidget", "invasionProjectUpdateError") + ": " + str(er))
                self.reset_invasion_project()
        else:
            self.reset_invasion_project()

    def parse_invasion_project(self, data: ProjectPoints) -> None:
        fomorian = float(data[0]) if len(data) > 0 else 0.0
        razorback = float(data[1]) if len(data) > 1 else 0.0
        unk = data[2] if len(data) > 2 else 0
        if (unk != 0):
            LogHandler.debug(translate("invasionWidget", "unknownInvasionProject") + str(unk))
        self.set_invasion_project(fomorian, razorback)

    def set_invasion_project(self, fomorian: float, razorback: float) -> None:
        self.FomorianPer.setToolTip("{:.2f}%".format(fomorian))
        self.RazorbackPer.setToolTip("{:.2f}%".format(razorback))
        self.FomorianPer.setValue(int(max(0.0, min(100.0, fomorian))))
        self.RazorbackPer.setValue(int(max(0.0, min(100.0, razorback))))

    def reset_invasion_project(self) -> None:
        self.FomorianPer.reset()
        self.RazorbackPer.reset()
        self.FomorianPer.setToolTip("")
        self.RazorbackPer.setToolTip("")


def get_first_reward_item(reward: dict) -> str:
    if (not reward):
        return ""
    if (reward.get('countedItems')):
        return reward['countedItems'][0]['ItemType']
    if (reward.get('items')):
        return reward['items'][0]
    if (reward.get('countedStoreItems')):
        return reward['countedStoreItems'][0]['StoreItem']
    return ""


def get_node_override_expiry(node_override: dict) -> str | None:
    return node_override.get('Expiry', {}).get('$date', {}).get('$numberLong')
