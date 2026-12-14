# coding=utf-8
import json

from PyQt6 import QtWidgets, QtCore, QtGui

from warframeAlert.components.common.Countdown import Countdown
from warframeAlert.constants.warframeTypes import FeaturedGuilds, PrimeAccessAvailability, PrimeVaultAvailabilities, \
    HiddenPlatformsType, TempData, ExperimentRecommended
from warframeAlert.services.translationService import translate
from warframeAlert.utils import timeUtils
from warframeAlert.utils.commonUtils import bool_to_yes_no, print_traceback
from warframeAlert.utils.fileUtils import get_cur_dir, get_separator
from warframeAlert.utils.gameTranslationUtils import get_node
from warframeAlert.utils.logUtils import LogHandler
from warframeAlert.utils.stringUtils import divide_message


DOJO_ICON_SIZE = 32
TIER_DOJO_ICONS = {1: "GhostLeaderEmblem.png", 2: "ShadowLeaderEmblem.png", 3: "StormLeaderEmblem.png",
                   4: "MountainLeaderEmblem.png", 5: "MoonLeaderEmblem.png"}
SPECIAL_DOJO_ICONS = {1: "DojoTorii.png", 2: "DojoLaurel.png", 9: "DojoTennobaum.png"}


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
        self.FeaturedDojoLab = QtWidgets.QLabel(translate("generalWidget", "featuredDojo"))
        self.FeaturedDojoLab.setFont(font)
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
        self.DojoFrame = QtWidgets.QFrame()
        self.DojoFrame.setObjectName("dojoCard")
        self.DojoFrame.setStyleSheet("QFrame#dojoCard { border: 1px solid #6b6b6b; border-radius: 6px; }")
        dojo_box = QtWidgets.QVBoxLayout(self.DojoFrame)
        dojo_box.addWidget(self.FeaturedDojoLab)
        dojo_box.addWidget(self.FeaturedDojo)
        self.dojo_rows = []
        self.DojoGrid = QtWidgets.QGridLayout()
        self.DojoGrid.setColumnStretch(1, 1)
        self.DojoGrid.setColumnStretch(3, 1)
        dojo_box.addLayout(self.DojoGrid)
        self.gridOther.addWidget(self.DojoFrame, 7, 0, 1, 2)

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
        for dojo in data:
            try:
                dojo_id = dojo['_id']['$oid']
                alliance_id = None
                if ('AllianceId' in dojo):
                    alliance_id = dojo['AllianceId']['$oid']
                tier = int(dojo['Tier'])
                name = dojo['Name']
                emblem_active = dojo['Emblem'] if 'Emblem' in dojo else False
                hidden_platform = dojo['HiddenPlatforms'] if 'HiddenPlatforms' in dojo else None
                guild.append((name, dojo_id, alliance_id, emblem_active, tier, hidden_platform, dojo.get('IconOverride')))
            except Exception as er:
                LogHandler.err(translate("otherWidgetTab", "featureDojoUpdateError") + ": " + repr(er))
                print_traceback(translate("otherWidgetTab", "featureDojoUpdateError") + ": " + repr(er))
        self.set_featured_dojo(guild)

    def set_featured_dojo(self, dojo:  list[tuple[str, str, str, bool, int, HiddenPlatformsType, int]]) -> None:
        for icon_label, text_label in self.dojo_rows:
            for label in (icon_label, text_label):
                self.DojoGrid.removeWidget(label)
                label.hide()
                label.setParent(None)
        self.dojo_rows = []
        rows = (len(dojo) + 1) // 2

        for name, dojo_id, alliance_id, emblem_active, tier, hidden_platform, icon in sorted(dojo, key=lambda item: item[4], reverse=True):
            tier_name, tier_id_name = get_clan_tier_names(tier)
            tooltip = tier_id_name + ": " + dojo_id
            tooltip += build_dojo_tooltip_line(alliance_id, emblem_active, hidden_platform, icon)

            icon_label = QtWidgets.QLabel()
            icon_label.setFixedSize(DOJO_ICON_SIZE, DOJO_ICON_SIZE)
            image = get_dojo_icon(tier, icon)
            if (image is not None):
                icon_label.setPixmap(load_dojo_icon(image, self.DojoFrame.devicePixelRatioF()))
            text_label = QtWidgets.QLabel(tier_name + ": " + name)
            text_label.setTextFormat(QtCore.Qt.TextFormat.PlainText)
            for label in (icon_label, text_label):
                label.setToolTip(tooltip.rstrip("\n"))

            column, row = divmod(len(self.dojo_rows), rows)
            self.DojoGrid.addWidget(icon_label, row, column * 2)
            self.DojoGrid.addWidget(text_label, row, column * 2 + 1)
            self.dojo_rows.append((icon_label, text_label))

        self.FeaturedDojo.setHidden(len(self.dojo_rows) > 0)

    def reset_featured_dojo(self) -> None:
        self.set_featured_dojo([])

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


def get_dojo_icon(tier: int, icon: int) -> str | None:
    if (icon in SPECIAL_DOJO_ICONS):
        return SPECIAL_DOJO_ICONS[icon]
    if (icon in (None, 4, 5, 6) and tier in TIER_DOJO_ICONS):
        return TIER_DOJO_ICONS[tier]
    message = translate("generalWidget", "unknownDojoIcon") + ": IconOverride " + str(icon) + ", Tier " + str(tier)
    print(message)
    LogHandler.err(message)
    return None


def load_dojo_icon(image: str, ratio: float) -> QtGui.QPixmap:
    path = get_separator().join([get_cur_dir(), "assets", "icon", image])
    size = round(DOJO_ICON_SIZE * ratio)
    pixmap = QtGui.QPixmap(path).scaled(size, size, QtCore.Qt.AspectRatioMode.KeepAspectRatio,
                                        QtCore.Qt.TransformationMode.SmoothTransformation)
    pixmap.setDevicePixelRatio(ratio)
    return pixmap


def get_clan_tier_names(tier: int) -> tuple[str, str]:
    names = {1: (translate("generalWidget", "tier1"), translate("generalWidget", "tier1Id")),
             2: (translate("generalWidget", "tier2"), translate("generalWidget", "tier2Id")),
             3: (translate("generalWidget", "tier3"), translate("generalWidget", "tier3Id")),
             4: (translate("generalWidget", "tier4"), translate("generalWidget", "tier4Id")),
             5: (translate("generalWidget", "tier5"), translate("generalWidget", "tier5Id"))}
    return names.get(tier, ("Tier " + str(tier), "ID Tier " + str(tier)))


def get_hidden_platforms(platform: HiddenPlatformsType) -> list:
    names = (('PLATFORM_CROSS_PLATFORM', translate("generalWidget", "crossPlatform")),
             ('PLATFORM_IOS', translate("generalWidget", "ios")),
             ('PLATFORM_SWITCH', translate("generalWidget", "switch")))
    return [name for key, name in names if platform and platform.get(key)]


def build_dojo_tooltip_line(alliance_id: str, has_emblem: bool, platform: HiddenPlatformsType,
                            icon: int) -> str:
    if (alliance_id is not None):
        tooltip = " (" + translate("generalWidget", "guildAllianceId") + " " + alliance_id + ", "
    else:
        tooltip = " (" + translate("generalWidget", "noAlliance") + ", "
    tooltip += translate("generalWidget", "hasEmblem") + ": " + bool_to_yes_no(has_emblem)
    hidden = get_hidden_platforms(platform)
    if (hidden):
        tooltip += ", " + translate("generalWidget", "hiddenOn") + ": " + ", ".join(hidden)
    if (icon is not None):
        tooltip += ", IconOverride: " + str(icon)
    tooltip += ")\n"
    return tooltip
