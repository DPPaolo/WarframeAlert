# coding=utf-8
from typing import List

from PyQt6 import QtWidgets, QtGui, QtCore

from warframeAlert.services.translationService import translate
from warframeAlert.utils.commonUtils import bool_to_yes_no

COLUMNS = 2


class InGameMarketBox:
    def __init__(self) -> None:
        self.SaleCategory = QtWidgets.QLabel("N/D")
        self.SaleCount = QtWidgets.QLabel("")
        self.ItemLabels: List[QtWidgets.QLabel] = []

        self.Font = QtGui.QFont()
        self.Font.setBold(True)
        self.SaleCategory.setFont(self.Font)

        self.MarketFrame = QtWidgets.QFrame()
        self.MarketFrame.setObjectName("marketCategory")
        self.MarketFrame.setStyleSheet("QFrame#marketCategory { border: 1px solid #6b6b6b; border-radius: 6px; }")
        self.MarketFrame.setSizePolicy(QtWidgets.QSizePolicy.Policy.Preferred, QtWidgets.QSizePolicy.Policy.Maximum)

        self.MerBox = QtWidgets.QVBoxLayout(self.MarketFrame)
        self.MerBox.setContentsMargins(8, 6, 8, 6)

        self.HeaderBox = QtWidgets.QHBoxLayout()
        self.HeaderBox.addWidget(self.SaleCategory, 1)
        self.HeaderBox.addWidget(self.SaleCount, 0, QtCore.Qt.AlignmentFlag.AlignRight)

        self.ItemsGrid = QtWidgets.QGridLayout()
        for column in range(COLUMNS):
            self.ItemsGrid.setColumnStretch(column, 1)

        self.MerBox.addLayout(self.HeaderBox)
        self.MerBox.addLayout(self.ItemsGrid)

    def set_in_game_data(self, category_name: str, name: str, icon: str, add_to_menu: bool, items: List[str]) -> None:
        self.SaleCategory.setText(name)
        self.SaleCount.setText(str(len(items)) + " " + translate("inGameMarketBox", "items"))
        self.SaleCategory.setToolTip("\n".join([
            translate("inGameMarketBox", "internalName") + ": " + category_name,
            translate("inGameMarketBox", "icon") + ": " + icon,
            translate("inGameMarketBox", "addToMenu") + ": " + bool_to_yes_no(add_to_menu)]))

        for index, item in enumerate(items):
            label = QtWidgets.QLabel(item)
            label.setWordWrap(True)
            label.setTextFormat(QtCore.Qt.TextFormat.PlainText)
            self.ItemsGrid.addWidget(label, index // COLUMNS, index % COLUMNS)
            self.ItemLabels.append(label)

    def remove(self) -> None:
        self.MarketFrame.hide()
        self.MarketFrame.setParent(None)
