"""程序入口，初始化日志并启动主窗口。"""

import sys
from pathlib import Path

from utils.logger_drv import AppLogger


def SetWinAppId():
    """设置 Windows 任务栏应用标识，避免显示为 Python 默认图标。"""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        sAppId = "13IoS.MesLog.FinanceTracker"
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(sAppId)
    except Exception:
        pass


def Main():
    """启动 13IoS 个人追踪理财工具。"""
    SetWinAppId()
    cLogger = AppLogger()
    cLogger.Info("13IoS MesLog starting")

    try:
        from PySide6.QtGui import QIcon
        from PySide6.QtWidgets import QApplication
        from modules.gui_drv import MainWindow
    except ModuleNotFoundError as cErr:
        cLogger.Error(f"缺少运行依赖: {cErr}")
        cLogger.Error("请先执行: pip install -r requirements.txt")
        return 1

    cApp = QApplication(sys.argv)
    cRootPath = Path(__file__).resolve().parent
    cIconPath = cRootPath / "resource" / "app_icon.ico"
    if not cIconPath.exists():
        cIconPath = cRootPath / "resource" / "app_icon.png"
    if cIconPath.exists():
        cApp.setWindowIcon(QIcon(str(cIconPath)))
    cWin = MainWindow()
    if cIconPath.exists():
        cWin.setWindowIcon(QIcon(str(cIconPath)))
    cWin.show()
    return cApp.exec()


if __name__ == "__main__":
    sys.exit(Main())
