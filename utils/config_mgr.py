"""用户配置管理模块。"""

import json
from pathlib import Path

from utils.logger_drv import AppLogger


DEFAULT_USER_CONFIG = {
    "obsidianMarkdownPath": "D:/Obsidian/13IoS/003-Life/09-Secret/03-Me Logs.md",
    "financeDataPath": "resource/finance_records.json",
    "previewMarkdownPath": "temp/obsidian_sync_preview.md",
}


class ConfigMgr:
    """配置管理器单例，负责加载和保存用户配置。"""

    _cInstance = None

    def __new__(cls):
        """返回全局唯一配置实例。"""
        if cls._cInstance is None:
            cls._cInstance = super().__new__(cls)
            cls._cInstance._InitConfig()
        return cls._cInstance

    def _InitConfig(self):
        """加载配置文件，不存在时创建默认配置。"""
        self.cLogger = AppLogger()
        self.cRootPath = Path(__file__).resolve().parents[1]
        self.cConfigPath = self.cRootPath / "resource" / "user.json"
        self.cConfigPath.parent.mkdir(parents=True, exist_ok=True)
        if not self.cConfigPath.exists():
            self.cConfig = DEFAULT_USER_CONFIG.copy()
            self.Save()
        else:
            self.Load()

    def Load(self):
        """从 user.json 加载配置。"""
        with self.cConfigPath.open("r", encoding="utf-8") as cFile:
            self.cConfig = json.load(cFile)
        for sKey, oValue in DEFAULT_USER_CONFIG.items():
            self.cConfig.setdefault(sKey, oValue)

    def Save(self):
        """保存配置到 user.json。"""
        with self.cConfigPath.open("w", encoding="utf-8") as cFile:
            json.dump(self.cConfig, cFile, ensure_ascii=False, indent=2)

    def Get(self, sKey, oDefault=None):
        """读取配置项。"""
        return self.cConfig.get(sKey, oDefault)

    def Set(self, sKey, oValue):
        """设置并保存配置项。"""
        self.cConfig[sKey] = oValue
        self.Save()

    def ResolvePath(self, sPath):
        """将配置路径解析为绝对路径。"""
        cPath = Path(sPath)
        if not cPath.is_absolute():
            cPath = self.cRootPath / cPath
        return cPath
