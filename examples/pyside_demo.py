"""PySide6: re-scale on resize and on moving to another monitor."""
import sys

from PySide6.QtWidgets import QApplication, QLabel, QVBoxLayout, QWidget

import appdimens as ad
from appdimens.integrations import metrics_from_qt


class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.scope = ad.Dimens()
        self.label = QLabel("Hello, AppDimens")
        layout = QVBoxLayout(self)
        layout.addWidget(self.label)
        self.scope.add_listener(self.relayout)
        self.resize(360, 640)

    def showEvent(self, event):  # noqa: N802
        super().showEvent(event)
        self.windowHandle().screenChanged.connect(lambda _screen: self.update_scope())
        self.update_scope()

    def resizeEvent(self, event):  # noqa: N802
        super().resizeEvent(event)
        self.update_scope()

    def update_scope(self):
        self.scope.set_metrics(metrics_from_qt(self))

    def relayout(self, _metrics):
        s = self.scope  # Qt works in logical pixels, so no Px here
        self.layout().setContentsMargins(*[int(s.sdp(16))] * 4)
        self.label.setStyleSheet("font-size: %dpx;" % round(s.assp(18)))


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = Window()
    window.show()
    sys.exit(app.exec())
