# coding=utf-8
import json

from PyQt6 import QtWidgets, QtCore, QtGui

from warframeAlert.components.common.Countdown import Countdown
from warframeAlert.constants.warframeTypes import FeaturedGuilds, PrimeAccessAvailability, PrimeVaultAvailabilities, \
    HiddenPlatformsType, TempData, ExperimentRecommended
from warframeAlert.services.translationService import translate
from warframeAlert.utils import timeUtils
from warframeAlert.utils.commonUtils import bool_to_yes_no
from warframeAlert.utils.gameTranslationUtils import get_node
from warframeAlert.utils.logUtils import LogHandler
from warframeAlert.utils.stringUtils import divide_message


class GeneralInfoWidget():
    generalInfoWidget = None

    def __init__(self) -> None:
        self.generalInfoWidget = QtWidgets.QWidget()

        font = QtGui.QFont()
        font.setBold(True)

        self.Version = QtWidgets.QLabel(translate("generalWidget", "fileVersion") + ": N/D")
        self.MobVersion = QtWidgets.QLabel(translate("generalWidget", "mobileFileVersion") + ": N/D")
        self.ForceLogoutVersion = QtWidgets.QLabel(translate("generalWidget", "forceLogoutVersion") + ": N/D")
        self.DTLDSActivated = QtWidgets.QLabel(translate("generalWidget", "DTLSActivated") + ": N/D")
        self.SentientAnomalies = QtWidgets.QLabel(translate("generalWidget", "sentientAnomalies") + ": N/D")
        self.WorldSeedLab = QtWidgets.QLabel(translate("generalWidget", "worldSeed") + ": ")
        self.WorldSeed = QtWidgets.QLabel("N/D")
        self.PrimeAccessLab = QtWidgets.QLabel(translate("generalWidget", "primeAccessState") + ": ")
        self.PrimeAccess = QtWidgets.QLabel("N/D")
        self.PrimeVaultLab = QtWidgets.QLabel(translate("generalWidget", "primeVaultState") + ": ")
        self.PrimeVault = QtWidgets.QLabel("N/D")
        self.FeaturedDojoLab = QtWidgets.QLabel(translate("generalWidget", "featuredDojo") + ": ")
        self.FeaturedDojo = QtWidgets.QLabel("N/D")

        self.gridOther = QtWidgets.QGridLayout(self.generalInfoWidget)

        self.gridOther.addWidget(self.Version, 0, 0)
        self.gridOther.addWidget(self.MobVersion, 0, 1)
        self.gridOther.addWidget(self.ForceLogoutVersion, 1, 0)
        self.gridOther.addWidget(self.DTLDSActivated, 1, 1)
        self.gridOther.addWidget(self.SentientAnomalies, 2, 0)
        self.gridOther.addWidget(self.WorldSeedLab, 3, 0)
        self.gridOther.addWidget(self.WorldSeed, 4, 0, 1, 2)
        self.gridOther.addWidget(self.PrimeAccessLab, 5, 0)
        self.gridOther.addWidget(self.PrimeAccess, 5, 1)
        self.gridOther.addWidget(self.PrimeVaultLab, 6, 0)
        self.gridOther.addWidget(self.PrimeVault, 6, 1)
        self.gridOther.addWidget(self.FeaturedDojoLab, 7, 0)
        self.gridOther.addWidget(self.FeaturedDojo, 7, 1)

        self.ExperimentsLab = QtWidgets.QLabel(translate("generalWidget", "experiments") + ": ")
        self.Experiments = QtWidgets.QPlainTextEdit()
        self.Experiments.setReadOnly(True)
        self.gridOther.addWidget(self.ExperimentsLab, 8, 0)
        self.gridOther.addWidget(self.Experiments, 9, 0, 1, 2)
        self.parse_experiments([])

        self.generalInfoWidget.setLayout(self.gridOther)
        self.gridOther.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)

    def get_widget(self) -> QtWidgets.QWidget:
        return self.generalInfoWidget

    def set_other_datas(self, version: int, mob_version: str, world_seed: str,
                        force_logout: int, dtls: bool, temp_data: TempData) -> None:
        version_text = translate("generalWidget", "fileVersion") + ": " + str(version)
        mobile_version_text = translate("generalWidget", "mobileFileVersion") + ": " + str(mob_version)
        force_logout_text = translate("generalWidget", "forceLogoutVersion") + ": " + bool_to_yes_no(force_logout)
        dtls_active_text = translate("generalWidget", "DTLSActivated") + ": " + bool_to_yes_no(dtls)

        if ("sfn" in temp_data):
            sentient_anomalies_node = "CrewBattleNode" + str(temp_data["sfn"])
        else:
            sentient_anomalies_node = "/Lotus/Types/Keys/SortieBossKeyPhorid"
        anomalies_text = translate("generalWidget", "sentientAnomalies") + ": " + get_node(sentient_anomalies_node)[0]
        self.Version.setText(version_text)
        self.MobVersion.setText(mobile_version_text)
        self.ForceLogoutVersion.setText(force_logout_text)
        self.DTLDSActivated.setText(dtls_active_text)
        self.WorldSeed.setText(divide_message(world_seed, 100))
        self.SentientAnomalies.setText(anomalies_text)

    def parse_experiments(self, data: ExperimentRecommended) -> None:
        self.Experiments.setPlainText(json.dumps(data, indent=2, ensure_ascii=False) if data else "")
        self.ExperimentsLab.setHidden(not data)
        self.Experiments.setHidden(not data)

    def parse_featured_dojo(self, data: FeaturedGuilds) -> None:
        guild = []
        if (data):
            for dojo in data:
                dojo_id = dojo['_id']['$oid']
                alliance_id = None
                if ('AllianceId' in dojo):
                    alliance_id = dojo['AllianceId']['$oid']
                tier = int(dojo['Tier'])
                name = dojo['Name']
                emblem_active = dojo['Emblem'] if 'Emblem' in dojo else False
                hidden_platform = dojo['HiddenPlatforms'] if 'HiddenPlatforms' in dojo else None
                guild.append((name, dojo_id, alliance_id, emblem_active, tier, hidden_platform))
            self.set_featured_dojo(guild)

    def set_featured_dojo(self, dojo:  list[tuple[str, str, str, bool, int, HiddenPlatformsType]]) -> None:
        data = tooltip = ""

        for elem in dojo:
            tier = elem[4] % 5

            if (tier == 0):
                data += translate("generalWidget", "tier1") + ": " + elem[0] + "\n"
                tooltip += translate("generalWidget", "tier1Id") + ": " + elem[1]
                tooltip += build_dojo_tooltip_line(elem[1], elem[2], elem[3], elem[5])

            if (tier == 1):
                data += translate("generalWidget", "tier2") + ": " + elem[0] + "\n"
                tooltip += translate("generalWidget", "tier2Id") + ": " + elem[1]
                tooltip += build_dojo_tooltip_line(elem[1], elem[2], elem[3], elem[5])

            if (tier == 2):
                data += translate("generalWidget", "tier3") + ": " + elem[0] + "\n"
                tooltip += translate("generalWidget", "tier3Id") + ": " + elem[1]
                tooltip += build_dojo_tooltip_line(elem[1], elem[2], elem[3], elem[5])

            if (tier == 3):
                data += translate("generalWidget", "tier4") + ": " + elem[0] + "\n"
                tooltip += translate("generalWidget", "tier4Id") + ": " + elem[1]
                tooltip += build_dojo_tooltip_line(elem[1], elem[2], elem[3], elem[5])

            if (tier == 4):
                data += translate("generalWidget", "tier5") + ": " + elem[0] + "\n"
                tooltip += translate("generalWidget", "tier5Id") + ": " + elem[1]
                tooltip += build_dojo_tooltip_line(elem[1], elem[2], elem[3], elem[5])

        self.FeaturedDojo.setText(data)
        self.FeaturedDojo.setToolTip(tooltip)

    def reset_featured_dojo(self) -> None:
        self.FeaturedDojo.setText("N/D")

    def parse_prime_access(self, prime: PrimeAccessAvailability, vault_available: PrimeVaultAvailabilities) -> None:
        self.PrimeVault.setText("")
        if (prime['State'] == "PRIME1"):
            state = translate("generalWidget", "primeState1")  # White Skin?
        elif (prime['State'] == "PRIME2"):
            state = translate("generalWidget", "primeState2")  # Dark Skin?
        elif (prime['State'] == "COMING_SOON"):
            state = translate("generalWidget", "comingSoon")
        else:
            state = prime['State']
            LogHandler.debug(translate("generalWidget", "primeStateUnknown") + " " + state)
        self.PrimeAccess.setText(state)
        if (len(vault_available) > 5):
            LogHandler.debug(translate("generalWidget", "morePrimeVault"))
        if (len(vault_available) == 5):
            data = translate("generalWidget", "vault0") + ": " + str(vault_available[0]) + "\n"
            data += translate("generalWidget", "vault1") + ": " + str(vault_available[1]) + "\n"
            data += translate("generalWidget", "vault2") + ": " + str(vault_available[2]) + "\n"
            data += translate("generalWidget", "vault3") + ": " + str(vault_available[3]) + "\n"
            data += translate("generalWidget", "vault4") + ": " + str(vault_available[4])
            self.PrimeVault.setText(data)

    def reset_prime_access(self) -> None:
        self.PrimeAccess.setText("N/D")
        self.PrimeVault.setText("N/D")


def build_dojo_tooltip_line(dojo_id: str, alliance_id: str, has_emblem: bool, platform: HiddenPlatformsType) -> str:
    tooltip = " ("
    if (alliance_id is not None):
        tooltip = " (" + translate("generalWidget", "guildAllianceId") + " " + alliance_id + ", "
    else:
        tooltip += dojo_id + " " + translate("generalWidget", "noAlliance") + ", "
    tooltip += translate("generalWidget", "hasEmblem") + ": " + bool_to_yes_no(has_emblem)
    if (platform is not None):
        tooltip += ","
        cross_platform = False if ('PLATFORM_CROSS_PLATFORM' not in platform) else platform['PLATFORM_CROSS_PLATFORM']
        ios = False if ('PLATFORM_IOS' not in platform) else platform['PLATFORM_IOS']
        switch = False if ('PLATFORM_SWITCH' not in platform) else platform['PLATFORM_SWITCH']
        tooltip += translate("generalWidget", "crossPlatform") + ": " + bool_to_yes_no(cross_platform)
        tooltip += ", " + translate("generalWidget", "ios") + ": " + bool_to_yes_no(ios)
        tooltip += ", " + translate("generalWidget", "switch") + ": " + bool_to_yes_no(switch)
    tooltip += ")\n"
    return tooltip
