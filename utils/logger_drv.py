"""全局日志管理模块。"""

import logging
from datetime import datetime
from pathlib import Path


class AppLogger:
    """全局日志单例，统一输出到控制台和 logs 目录。"""

    _cInstance = None

    def __new__(cls):
        """返回全局唯一日志实例。"""
        if cls._cInstance is None:
            cls._cInstance = super().__new__(cls)
            cls._cInstance._InitLogger()
        return cls._cInstance

    def _InitLogger(self):
        """初始化日志输出处理器。"""
        self.cLogger = logging.getLogger("MesLog")
        if self.cLogger.handlers:
            return

        self.cLogger.setLevel(logging.INFO)
        cRootPath = Path(__file__).resolve().parents[1]
        cLogDir = cRootPath / "logs"
        cLogDir.mkdir(parents=True, exist_ok=True)
        cLogPath = cLogDir / f"{datetime.now().strftime('%Y-%m-%d')}.log"

        cFormatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

        cConsoleHandler = logging.StreamHandler()
        cConsoleHandler.setFormatter(cFormatter)
        self.cLogger.addHandler(cConsoleHandler)

        cFileHandler = logging.FileHandler(cLogPath, encoding="utf-8")
        cFileHandler.setFormatter(cFormatter)
        self.cLogger.addHandler(cFileHandler)

    def Info(self, sMsg):
        """输出普通日志。"""
        self.cLogger.info(sMsg)

    def Error(self, sMsg):
        """输出错误日志。"""
        self.cLogger.error(sMsg)

    def Warning(self, sMsg):
        """输出警告日志。"""
        self.cLogger.warning(sMsg)
