# coding=utf-8
from enum import Enum

from PyQt6 import QtGui, QtWidgets, QtCore

from warframeAlert.components.common.CommonImages import CommonImages
from warframeAlert.components.common.Countdown import Countdown
from warframeAlert.constants.files import DEFAULT_ALERT_IMAGE
from warframeAlert.services.translationService import translate
from warframeAlert.utils import timeUtils
from warframeAlert.utils.fileUtils import get_separator, check_assets_file
from warframeAlert.utils.gameTranslationUtils import get_weekly_mission_desc, get_node, get_ayatan_sculpture, \
    get_ayatan_schedule, get_weekly_mission_requirement
from warframeAlert.utils.logUtils import LogHandler


class WeeklyMissionType(Enum):
    MAROO = 0,
    CLEM = 1,
    AMIR = 2


class WeeklyMission():

    def __init__(self, mission_type: WeeklyMissionType) -> None:
        self.mission_type = mission_type
        self.image = None
        self.reward = ""

        self.Font = QtGui.QFont()
        self.Font.setBold(True)

        self.MissionImg = CommonImages()

        self.MissionTitle = QtWidgets.QLabel("N/D")
        self.MissionLocation = QtWidgets.QLabel("N/D")
        self.AlertRew = QtWidgets.QLabel("N/D")
        self.ResetTime = Countdown(translate("weeklyWidget", "resetIn"))
        self.ResetTime.TimeOut.connect(self.refresh)

        self.MissionTitle.setFont(self.Font)
        self.MissionLocation.setFont(self.Font)
        self.AlertRew.setFont(self.Font)

        self.MissionFrame = QtWidgets.QFrame()
        self.MissionFrame.setObjectName("weeklyMission")
        self.MissionFrame.setStyleSheet("QFrame#weeklyMission { border: 1px solid #6b6b6b; border-radius: 6px; }")
        self.MissionFrame.setSizePolicy(QtWidgets.QSizePolicy.Policy.Preferred, QtWidgets.QSizePolicy.Policy.Maximum)

        self.MissionVBox = QtWidgets.QVBoxLayout()
        self.MissionBox = QtWidgets.QHBoxLayout(self.MissionFrame)
        self.MissionBox.setContentsMargins(8, 6, 8, 6)

        self.Requirement = QtWidgets.QLabel("")
        self.Requirement.hide()

        self.TitleRow = QtWidgets.QHBoxLayout()
        self.TitleRow.addWidget(self.MissionTitle, 1)
        self.TitleRow.addWidget(self.ResetTime.TimeLab, 0, QtCore.Qt.AlignmentFlag.AlignRight | QtCore.Qt.AlignmentFlag.AlignTop)

        self.MissionVBox.addLayout(self.TitleRow)
        self.MissionVBox.addWidget(self.MissionLocation)
        self.MissionVBox.addWidget(self.AlertRew)
        self.MissionVBox.addWidget(self.Requirement)

        self.MissionBox.addWidget(self.MissionImg.image)
        self.MissionBox.addLayout(self.MissionVBox, 1)

        self.add_info(mission_type)
        self.refresh()

    def add_info(self, mission_type: WeeklyMissionType) -> None:
        mission_desc = get_weekly_mission_desc(mission_type.name)
        image = "???"
        match mission_type:
            case WeeklyMissionType.MAROO:
                image = "Maroo"
            case WeeklyMissionType.CLEM:
                image = "Clem"
            case WeeklyMissionType.AMIR:
                image = "Amir"

        self.reward = mission_desc[2]
        requirement = get_weekly_mission_requirement(mission_type.name)
        if (requirement != ""):
            self.Requirement.setText(translate("weeklyWidget", "requirement") + ": " + requirement)
            self.Requirement.show()
        self.set_mission_data(mission_desc[0], mission_desc[1], mission_desc[2])
        self.set_mission_image(image)

    def set_mission_data(self, mission_title: str, mission_location: str, mission_rewards: str) -> None:
        self.MissionTitle.setText(mission_title)
        if (mission_location != ""):
            node, planet = get_node(mission_location)
            self.MissionLocation.setText(node + " " + planet)
        else:
            self.MissionLocation.hide()
        self.AlertRew.setText(mission_rewards)

    def refresh(self) -> None:
        now = int(timeUtils.get_local_time())
        reset = timeUtils.get_next_weekly_reset(now)
        self.ResetTime.set_countdown(reset)
        self.ResetTime.set_tooltip(translate("weeklyWidget", "resetAt") + ": " + timeUtils.get_time(str(reset)))
        self.ResetTime.start()
        if (self.mission_type == WeeklyMissionType.MAROO):
            self.AlertRew.setText(get_ayatan_sculpture(now))
            schedule = get_ayatan_schedule(now, 5)
            self.AlertRew.setToolTip(translate("weeklyWidget", "nextSculptures") + ":\n" + "\n".join(
                timeUtils.get_date_time(str(start)) + " - " + name for start, name in schedule))

    def remove(self) -> None:
        self.ResetTime.stop_timer()
        self.MissionFrame.hide()
        self.MissionFrame.setParent(None)

    def set_mission_image(self, image_name: str) -> None:
        image_path = "assets" + get_separator() + "image" + get_separator() + image_name

        if (not check_assets_file(image_name)):
            self.set_default_mission_image()
            LogHandler.debug(translate("alert", "alertImgNotFound") + ": " + image_name)
        else:
            self.MissionImg.set_image(image_path)
            self.MissionImg.set_image_dimension(80, 80, QtCore.Qt.AspectRatioMode.KeepAspectRatio)
            self.image = image_path

    def set_default_mission_image(self) -> None:
        image_name = "assets" + get_separator() + "image" + get_separator() + DEFAULT_ALERT_IMAGE
        self.MissionImg.set_image(image_name)
        self.MissionImg.set_image_dimension(80, 80, QtCore.Qt.AspectRatioMode.KeepAspectRatio)
        self.image = image_name
