# coding=utf-8
from typing import List

from PyQt6 import QtWidgets, QtGui, QtCore


def format_number(value: int | float) -> str:
    if (float(value).is_integer()):
        return str(int(value))
    return str(value)


class MilestoneProgressBar(QtWidgets.QProgressBar):

    def __init__(self) -> None:
        super().__init__()
        self.milestones: List[int | float] = []

    def set_milestones(self, milestones: List[int | float]) -> None:
        self.milestones = list(milestones)
        self.updateGeometry()
        self.update()

    def get_scale_height(self) -> int:
        if (not self.milestones):
            return 0
        return self.fontMetrics().height()

    def sizeHint(self) -> QtCore.QSize:
        size = super().sizeHint()
        return QtCore.QSize(size.width(), size.height() + self.get_scale_height())

    def minimumSizeHint(self) -> QtCore.QSize:
        size = super().minimumSizeHint()
        return QtCore.QSize(size.width(), size.height() + self.get_scale_height())

    def paintEvent(self, event: QtGui.QPaintEvent) -> None:
        scale = self.get_scale_height()
        total = self.maximum() - self.minimum()
        if (scale == 0 or total <= 0):
            super().paintEvent(event)
            return
        painter = QtGui.QPainter(self)
        option = QtWidgets.QStyleOptionProgressBar()
        self.initStyleOption(option)
        option.rect = self.rect().adjusted(0, scale, 0, 0)
        self.style().drawControl(QtWidgets.QStyle.ControlElement.CE_ProgressBar, option, painter, self)
        color = self.palette().color(QtGui.QPalette.ColorRole.Text)
        painter.setPen(QtGui.QPen(color, 1))
        metrics = painter.fontMetrics()
        rect = self.rect()
        for milestone in self.milestones:
            if (0 < milestone < total):
                x = rect.left() + int(rect.width() * milestone / total)
                painter.drawLine(x, rect.top() + scale - 3, x, rect.bottom() - 2)
                text = format_number(milestone)
                width = metrics.horizontalAdvance(text)
                left = min(max(x - width // 2, rect.left()), rect.right() - width)
                painter.drawText(left, rect.top() + metrics.ascent(), text)
        painter.end()
