"""主窗口框架与页面切换逻辑。"""

from PySide6.QtWidgets import QMainWindow, QStackedWidget

from modules.finance_gui import FinancePage


class MainWindow(QMainWindow):
    """应用主窗口，承载理财追踪页面。"""

    def __init__(self):
        """初始化主窗口。"""
        super().__init__()
        self.setWindowTitle("13IoS MesLog")
        self.resize(1200, 1060)
        self.cStack = QStackedWidget()
        self.setCentralWidget(self.cStack)
        self.cFinancePage = FinancePage()
        self.cStack.addWidget(self.cFinancePage)
