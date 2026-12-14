# coding=utf-8
from typing import Tuple

from PyQt6 import QtWidgets, QtCore, QtGui

from warframeAlert.components.common.FissureBox import FissureBox
from warframeAlert.components.widget.RelicWidget import RelicWidget
from warframeAlert.constants.warframeTypes import VoidStorms, ActiveMissions
from warframeAlert.services.notificationService import NotificationService
from warframeAlert.services.optionHandlerService import OptionsHandler
from warframeAlert.services.translationService import translate
from warframeAlert.utils import timeUtils
from warframeAlert.utils.commonUtils import print_traceback
from warframeAlert.utils.gameTranslationUtils import get_node, get_mission_type, get_region, \
    get_sol_nodes, translate_node_mission
from warframeAlert.utils.logUtils import LogHandler


class FissureWidgetTab():

    def __init__(self) -> None:
        self.alerts = {'ActiveMissions': [], 'HardActiveMissions': [], 'VoidStorms': []}
        self.sol_nodes = {}
        self.GeneralFissureWidget = QtWidgets.QWidget()

        self.FissureWidget = QtWidgets.QWidget()
        self.HardFissureWidget = QtWidgets.QWidget()
        self.VoidStormWidget = QtWidgets.QWidget()

        self.gridFissure = QtWidgets.QGridLayout()
        self.gridHardFissure = QtWidgets.QGridLayout()
        self.gridVoidStorm = QtWidgets.QGridLayout()

        self.FissureTabber = QtWidgets.QTabWidget()

        self.NoFissureLabel = QtWidgets.QLabel(translate("fissureWidgetTab", "NoFissure"))
        self.NoHardFissureLabel = QtWidgets.QLabel(translate("fissureWidgetTab", "NoHardFissure"))
        self.NoVoidStormLabel = QtWidgets.QLabel(translate("fissureWidgetTab", "NoVoidStorms"))

        self.gridFissure.addWidget(self.NoFissureLabel, 0, 0, 1, 6)
        self.gridHardFissure.addWidget(self.NoHardFissureLabel, 0, 0, 1, 6)
        self.gridVoidStorm.addWidget(self.NoVoidStormLabel, 0, 0, 1, 6)

        self.FissureScrollBar = QtWidgets.QScrollArea()
        self.HardFissureScrollBar = QtWidgets.QScrollArea()
        self.VoidStormScrollBar = QtWidgets.QScrollArea()

        self.FissureScrollBar.setWidgetResizable(True)
        self.HardFissureScrollBar.setWidgetResizable(True)
        self.VoidStormScrollBar.setWidgetResizable(True)

        self.FissureScrollBar.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.HardFissureScrollBar.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.VoidStormScrollBar.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self.FissureScrollBar.setBackgroundRole(QtGui.QPalette.ColorRole.NoRole)
        self.HardFissureScrollBar.setBackgroundRole(QtGui.QPalette.ColorRole.NoRole)
        self.VoidStormScrollBar.setBackgroundRole(QtGui.QPalette.ColorRole.NoRole)

        self.FissureWidget.setLayout(self.gridFissure)
        self.HardFissureWidget.setLayout(self.gridHardFissure)
        self.VoidStormWidget.setLayout(self.gridVoidStorm)

        self.FissureScrollBar.setWidget(self.FissureWidget)
        self.HardFissureScrollBar.setWidget(self.HardFissureWidget)
        self.VoidStormScrollBar.setWidget(self.VoidStormWidget)

        self.FissureTabber.insertTab(0, self.FissureScrollBar, translate("fissureWidgetTab", "NormalFissure"))
        self.FissureTabber.insertTab(1, self.HardFissureScrollBar, translate("fissureWidgetTab", "HardFissure"))
        self.FissureTabber.insertTab(2, self.VoidStormScrollBar, translate("fissureWidgetTab", "VoidStorm"))

        self.RelicWidget = None
        self.RelicButton = QtWidgets.QPushButton(translate("fissureWidgetTab", "viewRelics"))
        self.RelicButton.clicked.connect(self.open_relics)

        self.gridFissure2 = QtWidgets.QGridLayout(self.GeneralFissureWidget)
        self.gridFissure2.addWidget(self.RelicButton, 0, 0)
        self.gridFissure2.addWidget(self.FissureTabber, 1, 0)
        self.gridFissure2.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)

        self.gridFissure.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)
        self.gridHardFissure.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)
        self.gridVoidStorm.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)
        for grid in (self.gridFissure, self.gridHardFissure, self.gridVoidStorm):
            for column in range(0, 6):
                grid.setColumnStretch(column, 1)
        self.GeneralFissureWidget.setLayout(self.gridFissure2)

    def get_widget(self) -> QtWidgets.QWidget:
        return self.GeneralFissureWidget

    def update_fissure(self, fissure_data: ActiveMissions, void_storm_data: VoidStorms) -> None:
        if (OptionsHandler.get_option("Tab/Fissure") == 1):
            try:
                self.parse_fissure(fissure_data, void_storm_data)
            except Exception as er:
                LogHandler.err(translate("fissureWidgetTab", "errorRelics") + ": " + str(er))
                print_traceback(translate("fissureWidgetTab", "errorRelics") + ": " + str(er))
                self.reset_fissure()
                return
        else:
            self.reset_fissure()

    def parse_fissure(self, fissure_data: ActiveMissions, void_storm_data: VoidStorms) -> None:
        old_fissures = {fissure.get_fissure_id(): fissure for boxes in self.alerts.values() for fissure in boxes}
        parsed = {key: [] for key in self.alerts}
        self.sol_nodes = get_sol_nodes()

        for data, create_fissure in ((fissure_data, self.create_fissure), (void_storm_data, self.create_void_storm)):
            for fissure in data:
                try:
                    end = fissure['Expiry']['$date']['$numberLong']
                    if (int(end[:10]) <= int(timeUtils.get_local_time())):
                        continue
                    fissure_id = fissure['_id']['$oid']
                    key = 'HardActiveMissions' if fissure.get('Hard') else 'ActiveMissions'
                    if ('ActiveMissionTier' in fissure):
                        key = 'VoidStorms'
                    box = old_fissures.get(fissure_id) or create_fissure(fissure)
                    parsed[key].append(box)
                except Exception as er:
                    LogHandler.err(translate("fissureWidgetTab", "errorRelics") + ": " + str(er))
                    print_traceback(translate("fissureWidgetTab", "errorRelics") + ": " + str(er))

        for key in parsed:
            parsed[key].sort(key=lambda item: (item.tier_number, item.end))

        self.show_fissures(parsed)
        self.notify_fissures([box for boxes in parsed.values() for box in boxes
                              if box.get_fissure_id() not in old_fissures])

    def create_fissure(self, fissure: dict) -> FissureBox:
        node, plan = get_node(fissure['Node'])
        mis = get_mission_type(fissure['MissionType'])
        n_tier, tier = get_relic_tier(fissure['Modifier'])
        region = get_region(fissure['Region'] - 1)
        return self.create_box(fissure, fissure['Seed'], node, plan, mis, (n_tier, tier), region)

    def create_void_storm(self, void_storm: dict) -> FissureBox:
        node, plan = get_node(void_storm['Node'])
        mission = self.sol_nodes.get(void_storm['Node'], {}).get('type')
        mis = translate_node_mission(mission) if mission else "Railjack"
        tier = get_relic_tier(void_storm['ActiveMissionTier'])
        return self.create_box(void_storm, -1, node, plan, mis, tier, "")

    def create_box(self, data: dict, seed: int, node: str, plan: str, mission: str, tier: Tuple[int, str],
                   region: str) -> FissureBox:
        init = data['Activation']['$date']['$numberLong']
        end = data['Expiry']['$date']['$numberLong']
        box = FissureBox(data['_id']['$oid'], seed)
        box.tier_number = tier[0]
        box.set_fissure_data(node, plan, mission, init, end, tier[1], region)
        box.set_faction(self.sol_nodes.get(data['Node'], {}).get('enemy') or "")
        box.FisTime.TimeOut.connect(self.remove_expired)
        return box

    def show_fissures(self, parsed: dict) -> None:
        grids = {'ActiveMissions': (self.gridFissure, self.NoFissureLabel),
                 'HardActiveMissions': (self.gridHardFissure, self.NoHardFissureLabel),
                 'VoidStorms': (self.gridVoidStorm, self.NoVoidStormLabel)}

        for key, (grid, empty_label) in grids.items():
            for box in self.alerts[key]:
                for widget in box.widgets:
                    grid.removeWidget(widget)
                if (box not in parsed[key]):
                    box.FisTime.stop_timer()
                    for widget in box.widgets:
                        widget.hide()
                        widget.setParent(None)
            for i in range(0, len(parsed[key])):
                for column, widget in enumerate(parsed[key][i].widgets):
                    grid.addWidget(widget, i + 1, column)
            self.alerts[key] = parsed[key]
            empty_label.setHidden(len(parsed[key]) > 0)

    def notify_fissures(self, new_fissures: list) -> None:
        for box in new_fissures:
            NotificationService.send_notification(box.get_title(), box.to_string(), None)

    def remove_expired(self) -> None:
        self.show_fissures({key: [box for box in boxes if not box.is_expired()]
                            for key, boxes in self.alerts.items()})

    def reset_fissure(self) -> None:
        self.remove_expired()

    def open_relics(self) -> None:
        self.RelicWidget = RelicWidget()
        self.RelicWidget.show()


def get_relic_tier(tier: str) -> Tuple[int, str]:
    match tier[-1]:
        case "1":
            return 1, "T1 Lith"
        case "2":
            return 2, "T2 Meso"
        case "3":
            return 3, "T3 Neo"
        case "4":
            return 4, "T4 Axi"
        case "5":
            return 5, "T5 Requiem"
        case "6":
            return 6, "T6 Omnia"
        case _:
            print(translate("relicWidget", "unknownRelicTier") + ": " + tier)
            LogHandler.err(translate("relicWidget", "unknownRelicTier") + ": " + tier)
            return int(tier[-1]), tier
