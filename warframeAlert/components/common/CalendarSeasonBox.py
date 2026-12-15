# coding=utf-8
from typing import List

from PyQt6 import QtGui, QtWidgets, QtCore

from warframeAlert.components.common.CalendarDayBox import CalendarDayBox
from warframeAlert.components.common.Countdown import Countdown
from warframeAlert.constants.warframeTypes import CalendarSeason
from warframeAlert.services.translationService import translate
from warframeAlert.utils import timeUtils
from warframeAlert.utils.gameTranslationUtils import get_1999_season, get_item_names


class CalendarSeasonBox():

    def __init__(self) -> None:
        self.Font = QtGui.QFont()
        self.Font.setBold(True)

        self.alerts: dict[str, list[CalendarDayBox]] = {'CalendarsDays': []}
        self.season = None

        self.SeasonEndTime = Countdown(translate("calendarSeasonBox", "end"))
        self.SeasonEndTime.TimeOut.connect(self.calendar_not_available)
        self.SeasonLabel = QtWidgets.QLabel("N/D")

        self.SeasonYear = QtWidgets.QLabel("N/D")
        self.SeasonVersion = QtWidgets.QLabel("N/D")
        self.SeasonRequirements = QtWidgets.QLabel("N/D")

        self.CalendarGrid = QtWidgets.QGridLayout()

        self.CalendarGrid.addWidget(self.SeasonEndTime.TimeLab, 0, 0)
        self.CalendarGrid.addWidget(self.SeasonLabel, 0, 1)
        self.CalendarGrid.addWidget(self.SeasonYear, 0, 2)
        self.CalendarGrid.addWidget(self.SeasonVersion, 0, 3)
        self.CalendarGrid.addWidget(self.SeasonRequirements, 1, 0, 1, 4)

        self.CalendarGrid.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)

        self.CalendarDaysWidget = QtWidgets.QWidget()
        self.gridCalendarDays = QtWidgets.QGridLayout(self.CalendarDaysWidget)
        self.gridCalendarDays.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)

        self.CalendarDaysScrollBar = QtWidgets.QScrollArea()
        self.CalendarDaysScrollBar.setWidgetResizable(True)

        self.CalendarDaysWidget.setLayout(self.gridCalendarDays)

        self.CalendarDaysScrollBar.setWidget(self.CalendarDaysWidget)

        self.CalendarDaysScrollBar.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self.CalendarGrid.addWidget(self.CalendarDaysScrollBar, 2, 0, 1, 4)

    def set_season(self, season: CalendarSeason) -> None:
        if (season == self.season):
            return
        self.season = season
        self.set_data(season['Activation']['$date']['$numberLong'], season['Expiry']['$date']['$numberLong'][:10],
                      season.get('Season', ""), season.get('YearIteration', 0), season.get('Version', 0),
                      season.get('UpgradeAvaliabilityRequirements', []))
        self.reset_calendar_days()
        days = [day for day in season.get('Days', []) if len(day.get('events', [])) > 0]
        rewards = [event['reward'] for day in days for event in day['events'] if 'reward' in event]
        reward_names = get_item_names(rewards)
        for day in sorted(days, key=lambda item: item['day']):
            day_box = CalendarDayBox(day['day'])
            day_box.set_events(day['events'], reward_names)
            self.gridCalendarDays.addWidget(day_box.DayFrame, len(self.alerts['CalendarsDays']), 0)
            self.alerts['CalendarsDays'].append(day_box)

    def set_data(self, init: str, end: str, season: str,
                 year_iteration: int, version: int, requirements: List[str]) -> None:
        start = timeUtils.get_time(init)
        self.SeasonEndTime.set_tooltip(translate("calendarSeasonBox", "start") + ": " + start)
        self.SeasonEndTime.set_countdown(end)
        self.SeasonEndTime.start()
        season = get_1999_season(season)
        self.SeasonLabel.setText(translate("calendarSeasonBox", "season") + ": " + season)
        self.SeasonYear.setText(translate("calendarSeasonBox", "loop_number") + ": " + str(year_iteration))
        self.SeasonVersion.setText(translate("calendarSeasonBox", "version") + ": " + str(version))
        self.SeasonRequirements.setText(translate("calendarSeasonBox", "requirements") + ": " + ", ".join(requirements))

    def calendar_not_available(self) -> None:
        self.season = None
        self.SeasonEndTime.stop_timer()
        self.SeasonEndTime.TimeLab.setText(self.SeasonEndTime.name + " N/D")
        self.SeasonLabel.setText(translate("calendarSeasonBox", "season") + ": N/D")
        self.SeasonYear.setText(translate("calendarSeasonBox", "loop_number") + ": N/D")
        self.SeasonVersion.setText(translate("calendarSeasonBox", "version") + ": N/D")
        self.SeasonRequirements.setText(translate("calendarSeasonBox", "requirements") + ": N/D")
        self.reset_calendar_days()

    def reset_calendar_days(self) -> None:
        for day_box in self.alerts['CalendarsDays']:
            self.gridCalendarDays.removeWidget(day_box.DayFrame)
            day_box.remove()
        self.alerts['CalendarsDays'] = []
