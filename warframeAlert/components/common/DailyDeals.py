# coding=utf-8
from PyQt6 import QtWidgets, QtGui

from warframeAlert.components.common.CommonLabelWithImage import CommonLabelWithImage
from warframeAlert.components.common.Countdown import Countdown
from warframeAlert.services.translationService import translate
from warframeAlert.utils.fileUtils import get_separator
from warframeAlert.utils.timeUtils import get_time


class DailyDeals:
    def __init__(self) -> None:
        font = QtGui.QFont()
        font.setBold(True)

        self.DealsLab = QtWidgets.QLabel(translate("dailyDeals", "dailyDeals") + ": ")
        self.Deals = QtWidgets.QLabel("N/D")
        self.Deals.setFont(font)
        self.DealsEnd = Countdown(translate("dailyDeals", "end"))

        self.DealsAmount = QtWidgets.QLabel("N/D")
        self.DealsOriginalPriceLab = QtWidgets.QLabel(translate("dailyDeals", "price") + ": ")
        self.DealsOriginalPrice = QtWidgets.QLabel("N/D")
        platinum_image = "assets" + get_separator() + "icon" + get_separator() + "platinum.png"
        self.DealsPrice = CommonLabelWithImage(platinum_image, "N/D")
        self.DealsSales = QtWidgets.QLabel("N/D")

        font_barred = self.DealsOriginalPrice.font()
        font_barred.setStrikeOut(True)
        self.DealsOriginalPrice.setFont(font_barred)

        self.DealsFrame = QtWidgets.QFrame()
        self.DealsFrame.setObjectName("dealCard")
        self.DealsFrame.setStyleSheet("QFrame#dealCard { border: 1px solid #6b6b6b; border-radius: 6px; }")
        self.DealsBox = QtWidgets.QVBoxLayout(self.DealsFrame)

        self.DealsHBox1 = QtWidgets.QHBoxLayout()
        self.DealsHBox2 = QtWidgets.QHBoxLayout()
        self.DealsPriceBox = QtWidgets.QHBoxLayout()

        self.DealsHBox1.addWidget(self.DealsLab)
        self.DealsHBox1.addStretch(1)
        self.DealsHBox1.addWidget(self.Deals)
        self.DealsHBox1.addStretch(1)
        self.DealsHBox1.addWidget(self.DealsEnd.TimeLab)

        self.DealsPriceBox.addWidget(self.DealsOriginalPriceLab)
        self.DealsPriceBox.addWidget(self.DealsOriginalPrice)
        self.DealsPriceBox.addLayout(self.DealsPrice.LabelWithImage)

        self.DealsHBox2.addWidget(self.DealsAmount)
        self.DealsHBox2.addStretch(1)
        self.DealsHBox2.addLayout(self.DealsPriceBox)
        self.DealsHBox2.addStretch(1)
        self.DealsHBox2.addWidget(self.DealsSales)

        self.DealsBox.addLayout(self.DealsHBox1)
        self.DealsBox.addLayout(self.DealsHBox2)

    def set_deals_data(self, init: int, end: int, item: str, q_sold: int, q_total: int,
                       original_price: int, sales: int, price_sales: int) -> None:
        self.DealsEnd.set_countdown(end[:10])
        self.DealsEnd.start()

        strike_out_font = QtGui.QFont()
        strike_out_font.setStrikeOut(True)

        self.DealsLab.setToolTip(translate("dailyDeals", "start") + ": " + get_time(init))

        self.Deals.setText(item)

        self.DealsSales.setText(translate("dailyDeals", "sale") + " " + str(sales) + "%")

        remaining = q_total - q_sold
        if (remaining > 0):
            self.DealsAmount.setText(translate("dailyDeals", "remaining") + ": " + str(remaining) + " / " + str(q_total))
        else:
            self.DealsAmount.setText(translate("dailyDeals", "soldOut"))
            self.DealsAmount.setFont(self.Deals.font())

        self.DealsOriginalPrice.setText(str(original_price))
        self.DealsOriginalPrice.setFont(strike_out_font)

        self.DealsPrice.set_before_text(str(price_sales) + " Platinum")

    def remove(self) -> None:
        self.DealsEnd.stop_timer()
        self.DealsFrame.hide()
        self.DealsFrame.setParent(None)
