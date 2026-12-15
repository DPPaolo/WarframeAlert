# coding=utf-8
from typing import List

from PyQt6 import QtWidgets, QtCore, QtGui

from warframeAlert.components.common.CalendarSeasonBox import CalendarSeasonBox
from warframeAlert.components.common.CircuitBox import CircuitBox
from warframeAlert.components.common.SortieBox import SortieBox
from warframeAlert.components.common.WeeklyMission import WeeklyMission, WeeklyMissionType
from warframeAlert.constants.warframeTypes import LiteSorties, EndlessXpScheduleData, CalendarSeasons
from warframeAlert.services.optionHandlerService import OptionsHandler
from warframeAlert.services.translationService import translate
from warframeAlert.utils import timeUtils
from warframeAlert.utils.commonUtils import print_traceback
from warframeAlert.utils.gameTranslationUtils import get_mission_type, get_node
from warframeAlert.utils.logUtils import LogHandler


class WeeklyWidgetTab():

    def __init__(self) -> None:
        self.WeeklyWidget = QtWidgets.QWidget()

        self.alerts: dict[str, tuple[str, int]] = {'LiteSorties': ("", 0)}

        self.arcon_box = SortieBox(True)
        self.circuit_box = CircuitBox()
        self.circuit_schedule = []
        self.other_missions: dict[WeeklyMissionType, WeeklyMission] = {}
        self.circuit_box.CircuitTime.TimeOut.connect(self.refresh_circuit)
        self.calendar_box = CalendarSeasonBox()

        self.ArchonWidget = QtWidgets.QWidget()
        self.CircuitWidget = QtWidgets.QWidget()
        self.CalendarWidget = QtWidgets.QWidget()
        self.OtherWidget = QtWidgets.QWidget()

        self.gridArchon = QtWidgets.QGridLayout()
        self.gridCircuit = QtWidgets.QGridLayout()
        self.gridCalendar = QtWidgets.QGridLayout()
        self.gridOther = QtWidgets.QGridLayout()

        self.WeeklyTabber = QtWidgets.QTabWidget()

        self.OtherScrollBar = QtWidgets.QScrollArea()

        self.OtherScrollBar.setWidgetResizable(True)
        self.OtherScrollBar.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.OtherScrollBar.setBackgroundRole(QtGui.QPalette.ColorRole.NoRole)

        self.ArchonWidget.setLayout(self.arcon_box.SortieBox)
        self.CircuitWidget.setLayout(self.circuit_box.CircuitGrid)
        self.CalendarWidget.setLayout(self.calendar_box.CalendarGrid)
        self.OtherWidget.setLayout(self.gridOther)

        self.OtherScrollBar.setWidget(self.OtherWidget)

        self.WeeklyTabber.insertTab(0, self.ArchonWidget, translate("weeklyWidget", "archon"))
        self.WeeklyTabber.insertTab(1, self.CircuitWidget, translate("weeklyWidget", "circuit"))
        self.WeeklyTabber.insertTab(2, self.CalendarWidget, translate("weeklyWidget", "calendarSeason"))
        self.WeeklyTabber.insertTab(3, self.OtherScrollBar, translate("weeklyWidget", "other"))

        self.gridWeekly = QtWidgets.QGridLayout(self.WeeklyWidget)
        self.gridWeekly.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)

        self.gridArchon.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)
        self.gridCircuit.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)
        self.gridCalendar.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)
        self.gridOther.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)

        self.WeeklyWidget.setLayout(self.gridWeekly)

    def get_widget(self) -> QtWidgets.QWidget:
        return self.WeeklyTabber

    def update_lite_sortie(self, data: LiteSorties) -> None:
        if (OptionsHandler.get_option("Tab/Weekly") == 1):
            try:
                self.parse_lite_sortie(data)
            except Exception as er:
                LogHandler.err(translate("weeklyWidget", "archonError") + ": " + str(er))
                print_traceback(translate("weeklyWidget", "archonError") + ": " + str(er))
                self.arcon_box.sortie_not_available()
        else:
            self.arcon_box.sortie_not_available()

    def parse_lite_sortie(self, data: LiteSorties) -> None:
        if (data):
            for lite_sortie in data:
                archon_id = lite_sortie['_id']['$oid']
                seed = lite_sortie['Seed']

                actual_archon_id: tuple[str, int] = (archon_id, seed)

                if (self.alerts['LiteSorties'] == actual_archon_id):
                    return

                init = lite_sortie['Activation']['$date']['$numberLong']
                end = lite_sortie['Expiry']['$date']['$numberLong']
                boss = lite_sortie['Boss']
                reward = lite_sortie['Reward']
                self.arcon_box.set_sortie_data(init, end[:10], boss, reward, [])

                num = 0
                for variant in lite_sortie['Missions']:
                    num += 1
                    mission = get_mission_type(variant['missionType'])
                    modifier = ""
                    node, planet = get_node(variant['node'])
                    tile_set = ""
                    self.arcon_box.set_mission_data(num, mission, modifier, node, planet, tile_set)

                self.alerts['LiteSorties'] = actual_archon_id

        else:
            self.arcon_box.SortieBox.sortie_not_available()

    def update_calendar_season(self, data: CalendarSeasons) -> None:
        if (OptionsHandler.get_option("Tab/Weekly") == 1):
            try:
                self.parse_calendar_season(data)
            except Exception as er:
                LogHandler.err(translate("weeklyWidget", "calendarSeasonError") + ": " + str(er))
                print_traceback(translate("weeklyWidget", "calendarSeasonError") + ": " + str(er))
                self.calendar_box.calendar_not_available()
        else:
            self.calendar_box.calendar_not_available()

    def parse_calendar_season(self, data: CalendarSeasons) -> None:
        now = int(timeUtils.get_local_time())
        current = []
        for calendar_season in data or []:
            try:
                start = int(calendar_season['Activation']['$date']['$numberLong'][:10])
                end = int(calendar_season['Expiry']['$date']['$numberLong'][:10])
            except (KeyError, ValueError, TypeError) as er:
                LogHandler.err(translate("weeklyWidget", "calendarSeasonError") + ": " + repr(er))
                continue
            if (end > now):
                current.append((start, calendar_season))

        if (current):
            self.calendar_box.set_season(min(current, key=lambda item: item[0])[1])
        else:
            self.calendar_box.calendar_not_available()

    def update_other_weekly(self) -> None:
        if (OptionsHandler.get_option("Tab/Weekly") == 1):
            try:
                self.parse_other_weekly()
            except Exception as er:
                LogHandler.err(translate("weeklyWidget", "otherWeeklyError") + ": " + str(er))
                print_traceback(translate("weeklyWidget", "otherWeeklyError") + ": " + str(er))
        else:
            self.reset_other_weekly()

    def parse_other_weekly(self) -> None:
        for mission_type in (WeeklyMissionType.MAROO, WeeklyMissionType.CLEM, WeeklyMissionType.AMIR):
            if (mission_type not in self.other_missions):
                mission = WeeklyMission(mission_type)
                self.gridOther.addWidget(mission.MissionFrame, len(self.other_missions), 0)
                self.other_missions[mission_type] = mission
        for mission in self.other_missions.values():
            mission.refresh()

    def reset_other_weekly(self) -> None:
        for mission in self.other_missions.values():
            self.gridOther.removeWidget(mission.MissionFrame)
            mission.remove()
        self.other_missions = {}

    def update_endless_xp_choices(self, data: List[EndlessXpScheduleData]):
        if (OptionsHandler.get_option("Tab/Weekly") == 1):
            try:
                self.parse_endless_xp_choices(data)
            except Exception as er:
                LogHandler.err(translate("weeklyWidget", "circuitError") + ": " + str(er))
                print_traceback(translate("weeklyWidget", "circuitError") + ": " + str(er))
                self.circuit_box.circuit_not_available()
        else:
            self.circuit_box.circuit_not_available()

    def parse_endless_xp_choices(self, data: List[EndlessXpScheduleData]):
        self.circuit_schedule = data
        self.refresh_circuit()

    def refresh_circuit(self) -> None:
        now = int(timeUtils.get_local_time())
        for element in self.circuit_schedule:
            init = int(element['Activation']['$date']['$numberLong'][:10])
            end = int(element['Expiry']['$date']['$numberLong'][:10])
            if (init <= now < end):
                self.circuit_box.set_circuit_data(element)
                return
        self.circuit_box.circuit_not_available()
