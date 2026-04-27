"""理财记录业务逻辑与 Obsidian Markdown 同步模块。"""

import hashlib
import json
import re
import shutil
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

from utils.config_mgr import ConfigMgr
from utils.logger_drv import AppLogger


DATE_RE = re.compile(r"^#\s+(\d{4}-\d{1,2}-\d{1,2})\s*$")
ACCOUNT_RE = re.compile(r"^##\s+(.+?)\s*$")
PORTFOLIO_RE = re.compile(r"^###\s+(.+?)\s*$")
TOTAL_RE = re.compile(r"^(.*?)-([\d,]+)\s*$")


@dataclass
class PositionRow:
    """单条持仓或汇总记录。"""

    sector: str = ""
    name: str = ""
    action: str = ""
    before: float = 0.0
    after: float = 0.0
    change: str = ""
    note: str = ""
    bSummary: bool = False


@dataclass
class Portfolio:
    """账户下的仓位分组。"""

    name: str
    total: float = 0.0
    rows: list[PositionRow] = field(default_factory=list)


@dataclass
class Account:
    """每日记录中的账户。"""

    name: str
    total: float = 0.0
    portfolios: list[Portfolio] = field(default_factory=list)


@dataclass
class DailyRecord:
    """单日理财记录。"""

    date: str
    accounts: list[Account] = field(default_factory=list)


class FinanceMarkdownParser:
    """解析和生成理财记录 Markdown。"""

    def Parse(self, sContent):
        """将 Markdown 文本解析为每日记录列表。"""
        cRecords = []
        cCurrentDay = None
        cCurrentAccount = None
        cCurrentPortfolio = None
        bInTable = False

        for sRawLine in sContent.splitlines():
            sLine = sRawLine.strip()
            if not sLine:
                continue

            cDateMatch = DATE_RE.match(sLine)
            if cDateMatch:
                cCurrentDay = DailyRecord(date=self._NormDate(cDateMatch.group(1)))
                cRecords.append(cCurrentDay)
                cCurrentAccount = None
                cCurrentPortfolio = None
                bInTable = False
                continue

            cAccountMatch = ACCOUNT_RE.match(sLine)
            if cAccountMatch and cCurrentDay is not None:
                sName, fTotal = self._SplitNameTotal(cAccountMatch.group(1))
                cCurrentAccount = Account(name=sName, total=fTotal)
                cCurrentDay.accounts.append(cCurrentAccount)
                cCurrentPortfolio = None
                bInTable = False
                continue

            cPortfolioMatch = PORTFOLIO_RE.match(sLine)
            if cPortfolioMatch and cCurrentAccount is not None:
                sName, fTotal = self._SplitNameTotal(cPortfolioMatch.group(1))
                cCurrentPortfolio = Portfolio(name=sName, total=fTotal)
                cCurrentAccount.portfolios.append(cCurrentPortfolio)
                bInTable = False
                continue

            if sLine.startswith("|") and cCurrentDay is not None:
                if self._IsSeparatorLine(sLine):
                    bInTable = True
                    continue
                if not bInTable or self._IsHeaderLine(sLine):
                    continue

                if cCurrentPortfolio is None and cCurrentAccount is not None:
                    cCurrentPortfolio = Portfolio(name="默认", total=cCurrentAccount.total)
                    cCurrentAccount.portfolios.append(cCurrentPortfolio)

                if cCurrentPortfolio is not None:
                    cRow = self._ParseTableRow(sLine)
                    if cRow is not None:
                        cCurrentPortfolio.rows.append(cRow)

        return cRecords

    def Render(self, cRecords):
        """将每日记录列表渲染为 Markdown 文本。"""
        cLines = []
        for iDay, cDay in enumerate(cRecords):
            if iDay:
                cLines.extend(["", "---", ""])
            cLines.append(f"# {cDay.date}")
            cLines.append("")
            for cAccount in cDay.accounts:
                cLines.append(self._RenderHeading("##", cAccount.name, cAccount.total))
                for cPortfolio in cAccount.portfolios:
                    if cPortfolio.name != "默认":
                        cLines.append(self._RenderHeading("###", cPortfolio.name, cPortfolio.total))
                    cLines.extend(self._RenderTable(cPortfolio.rows))
                    cLines.append("")
        return "\n".join(cLines).rstrip() + "\n"

    def _RenderHeading(self, sLevel, sName, fTotal):
        """渲染带总金额的标题。"""
        if fTotal:
            return f"{sLevel} {sName}-{self._FmtAmount(fTotal)}"
        return f"{sLevel} {sName}"

    def _RenderTable(self, cRows):
        """渲染标准持仓表格。"""
        cLines = [
            "| 板块 | 名称 | 操作 | 前 | 后 | 变动 | 备注 |",
            "| --- | --- | --- | ---: | ---: | ---: | --- |",
        ]
        for cRow in cRows:
            cLines.append(
                "| "
                + " | ".join(
                    [
                        cRow.sector,
                        f"**{cRow.name}**" if cRow.bSummary else cRow.name,
                        cRow.action,
                        self._FmtAmount(cRow.before),
                        self._FmtAmount(cRow.after),
                        cRow.change,
                        cRow.note,
                    ]
                )
                + " |"
            )
        return cLines

    def _ParseTableRow(self, sLine):
        """解析单行 Markdown 表格。"""
        cCells = [self._CleanCell(sCell) for sCell in sLine.strip("|").split("|")]
        if len(cCells) < 5:
            return None
        while len(cCells) < 7:
            cCells.append("")

        sName = cCells[1]
        bSummary = sName in {"持有", "子弹"} or "持有" in sName or "子弹" in sName
        return PositionRow(
            sector=cCells[0],
            name=sName,
            action=cCells[2],
            before=self._ParseAmount(cCells[3]),
            after=self._ParseAmount(cCells[4]),
            change=cCells[5],
            note=cCells[6],
            bSummary=bSummary,
        )

    def _CleanCell(self, sCell):
        """清理 Markdown 单元格样式。"""
        sCell = sCell.strip()
        sCell = sCell.replace("==", "")
        sCell = sCell.replace("**", "")
        sCell = sCell.replace("*", "")
        return sCell.strip()

    def _ParseAmount(self, sValue):
        """解析金额，无法解析时返回 0。"""
        sValue = sValue.replace(",", "").strip()
        if not sValue or sValue == "-":
            return 0.0
        if sValue.endswith("%"):
            return 0.0
        try:
            return float(sValue)
        except ValueError:
            return 0.0

    def _FmtAmount(self, fValue):
        """格式化金额。"""
        if fValue == 0:
            return "0"
        if float(fValue).is_integer():
            return f"{int(fValue):,}"
        return f"{fValue:,.2f}"

    def _SplitNameTotal(self, sTitle):
        """从标题中分离名称和总金额。"""
        cMatch = TOTAL_RE.match(sTitle.strip())
        if not cMatch:
            return sTitle.strip(), 0.0
        return cMatch.group(1).strip(), self._ParseAmount(cMatch.group(2))

    def _NormDate(self, sDate):
        """将日期统一为 YYYY-M-D 形式。"""
        cDate = datetime.strptime(sDate, "%Y-%m-%d")
        return f"{cDate.year}-{cDate.month}-{cDate.day}"

    def _IsHeaderLine(self, sLine):
        """判断是否是表头行。"""
        return "板块" in sLine and "名称" in sLine

    def _IsSeparatorLine(self, sLine):
        """判断是否是 Markdown 表格分隔行。"""
        cCells = [sCell.strip() for sCell in sLine.strip("|").split("|")]
        return bool(cCells) and all(set(sCell) <= {"-", ":"} and "-" in sCell for sCell in cCells)


class FinanceDrv:
    """理财记录业务入口，负责数据持久化和同步。"""

    def __init__(self):
        """初始化业务对象。"""
        self.cLogger = AppLogger()
        self.cConfig = ConfigMgr()
        self.cParser = FinanceMarkdownParser()
        self.cDataPath = self.cConfig.ResolvePath(self.cConfig.Get("financeDataPath"))
        self.cPreviewPath = self.cConfig.ResolvePath(self.cConfig.Get("previewMarkdownPath"))
        self.cRecords = []
        self.cMeta = {}
        self.Load()

    def Load(self):
        """加载本地结构化数据。"""
        if not self.cDataPath.exists():
            self.cRecords = []
            self.cMeta = {}
            self.Save()
            return
        with self.cDataPath.open("r", encoding="utf-8") as cFile:
            cData = json.load(cFile)
        self.cRecords = [self._DailyFromDict(cItem) for cItem in cData.get("records", [])]
        self.cMeta = cData.get("meta", {})

    def Save(self):
        """保存本地结构化数据。"""
        self.cDataPath.parent.mkdir(parents=True, exist_ok=True)
        cData = {
            "meta": self.cMeta,
            "records": [asdict(cRecord) for cRecord in self.cRecords],
        }
        with self.cDataPath.open("w", encoding="utf-8") as cFile:
            json.dump(cData, cFile, ensure_ascii=False, indent=2)

    def ImportFromMarkdown(self, sPath=None):
        """从 Obsidian Markdown 导入记录并保存到本地数据。"""
        cPath = Path(sPath or self.cConfig.Get("obsidianMarkdownPath"))
        sContent = cPath.read_text(encoding="utf-8")
        self.cRecords = self.cParser.Parse(sContent)
        self.cMeta = {
            "sourceMarkdownPath": str(cPath),
            "sourceHash": self._HashText(sContent),
            "sourceMtime": cPath.stat().st_mtime,
            "lastImportAt": datetime.now().isoformat(timespec="seconds"),
        }
        self.Save()
        self.cLogger.Info(f"已导入 Markdown 记录: {cPath}")
        return len(self.cRecords)

    def BuildMarkdownPreview(self):
        """自动重算数据后生成同步预览文件，不覆盖 Obsidian 原文件。"""
        self.RecalculateRecords()
        self.Save()
        sContent = self.cParser.Render(self.cRecords)
        self.cPreviewPath.parent.mkdir(parents=True, exist_ok=True)
        self.cPreviewPath.write_text(sContent, encoding="utf-8")
        self.cLogger.Info(f"已生成同步预览: {self.cPreviewPath}")
        return self.cPreviewPath

    def SyncPreviewToObsidian(self):
        """将预览文件同步覆盖到 Obsidian，覆盖前自动备份。"""
        cSourcePath = self.cPreviewPath
        cTargetPath = Path(self.cConfig.Get("obsidianMarkdownPath"))
        if not cSourcePath.exists():
            raise FileNotFoundError("请先生成同步预览文件")

        if cTargetPath.exists():
            sCurrentContent = cTargetPath.read_text(encoding="utf-8")
            sCurrentHash = self._HashText(sCurrentContent)
            sLastHash = self.cMeta.get("sourceHash")
            if sLastHash and sCurrentHash != sLastHash:
                raise RuntimeError("Obsidian 文档已在导入后发生变化，请先重新导入再同步")
            sBackupName = cTargetPath.name + f".bak-{datetime.now().strftime('%Y%m%d%H%M%S')}"
            cBackupPath = cTargetPath.with_name(sBackupName)
            shutil.copy2(cTargetPath, cBackupPath)

        shutil.copy2(cSourcePath, cTargetPath)
        sContent = cTargetPath.read_text(encoding="utf-8")
        self.cMeta["sourceHash"] = self._HashText(sContent)
        self.cMeta["sourceMtime"] = cTargetPath.stat().st_mtime
        self.cMeta["lastSyncAt"] = datetime.now().isoformat(timespec="seconds")
        self.Save()
        self.cLogger.Info(f"已同步预览到 Obsidian: {cTargetPath}")

    def GetRecords(self):
        """返回所有每日记录。"""
        return self.cRecords

    def RecalculateRecords(self):
        """重算全部记录中的后值、变动、持有和子弹。"""
        for cRecord in self.cRecords:
            for cAccount in cRecord.accounts:
                for cPortfolio in cAccount.portfolios:
                    self._RecalculatePortfolio(cAccount, cPortfolio)

    def AddRecord(self, cRecord):
        """新增或替换某一天记录。"""
        self.cRecords = [cItem for cItem in self.cRecords if cItem.date != cRecord.date]
        self.cRecords.insert(0, cRecord)
        self.cRecords.sort(key=lambda cItem: datetime.strptime(cItem.date, "%Y-%m-%d"), reverse=True)
        self.Save()

    def GetLatestRecord(self):
        """获取最新一天记录。"""
        if not self.cRecords:
            return None
        return self.cRecords[0]

    def CloneLatestAsDate(self, sDate):
        """复制最新记录作为指定日期的新记录，并将上一日后值初始化为当日前值。"""
        cLatest = self.GetLatestRecord()
        if cLatest is None:
            cRecord = DailyRecord(date=sDate)
        else:
            cRecord = self._DailyFromDict(asdict(cLatest))
            cRecord.date = sDate
            self._ResetClonedRecord(cRecord)
        self.AddRecord(cRecord)
        return cRecord

    def _ResetClonedRecord(self, cRecord):
        """重置复制记录，使其成为新一天的初始状态。"""
        for cAccount in cRecord.accounts:
            for cPortfolio in cAccount.portfolios:
                for cRow in cPortfolio.rows:
                    cRow.before = cRow.after
                    cRow.action = "--" if not cRow.bSummary else ""
                    cRow.change = "0.00%"
                    cRow.note = ""

    def _RecalculatePortfolio(self, cAccount, cPortfolio):
        """重算单个仓位表格。"""
        fTotal = cPortfolio.total or cAccount.total
        if fTotal <= 0:
            return

        cHoldRow = None
        cBulletRow = None
        fBeforeSum = 0.0
        fAfterSum = 0.0

        for cRow in cPortfolio.rows:
            if cRow.bSummary and "持有" in cRow.name:
                cHoldRow = cRow
                continue
            if cRow.bSummary and "子弹" in cRow.name:
                cBulletRow = cRow
                continue
            if cRow.bSummary:
                continue

            fBeforeSum += cRow.before
            fAfter = self._CalcAfterValue(cRow)
            cRow.after = fAfter
            fAfterSum += fAfter
            cRow.change = self._FmtChange((fAfter - cRow.before) / fTotal * 100)

        if cHoldRow is not None:
            cHoldRow.before = fBeforeSum
            cHoldRow.after = fAfterSum
            cHoldRow.name = "持有"
            cHoldRow.action = ""
            cHoldRow.change = self._FmtChange((fAfterSum - fBeforeSum) / fTotal * 100)

        if cBulletRow is not None:
            fBulletBefore = fTotal - fBeforeSum
            fBulletAfter = fTotal - fAfterSum
            cBulletRow.before = fBulletBefore
            cBulletRow.after = fBulletAfter
            cBulletRow.name = "子弹"
            cBulletRow.action = ""
            cBulletRow.change = self._FmtChange((fBulletAfter - fBulletBefore) / fTotal * 100)

    def _CalcAfterValue(self, cRow):
        """根据前值和操作计算后值。"""
        fOpValue = self._ParseActionAmount(cRow.action)
        if fOpValue is not None:
            return cRow.before + fOpValue
        if cRow.action.strip() in {"", "--"}:
            return cRow.before
        return cRow.after

    def _ParseActionAmount(self, sAction):
        """解析操作金额，无法解析时返回 None。"""
        sAction = sAction.strip().replace(",", "")
        if not sAction or sAction == "--":
            return None
        try:
            return float(sAction)
        except ValueError:
            return None

    def _FmtChange(self, fValue):
        """格式化变动百分比，非零时使用 Obsidian 高亮。"""
        sValue = f"{fValue:+.2f}%" if abs(fValue) > 0.001 else "0.00%"
        if abs(fValue) > 0.001:
            return f"=={sValue}=="
        return sValue

    def _HashText(self, sContent):
        """计算文本哈希。"""
        return hashlib.sha256(sContent.encode("utf-8")).hexdigest()

    def _DailyFromDict(self, cData):
        """从字典恢复每日记录对象。"""
        return DailyRecord(
            date=cData["date"],
            accounts=[
                Account(
                    name=cAccount["name"],
                    total=cAccount.get("total", 0.0),
                    portfolios=[
                        Portfolio(
                            name=cPortfolio["name"],
                            total=cPortfolio.get("total", 0.0),
                            rows=[
                                PositionRow(
                                    sector=cRow.get("sector", ""),
                                    name=cRow.get("name", ""),
                                    action=cRow.get("action", ""),
                                    before=cRow.get("before", 0.0),
                                    after=cRow.get("after", 0.0),
                                    change=cRow.get("change", ""),
                                    note=cRow.get("note", ""),
                                    bSummary=cRow.get("bSummary", False),
                                )
                                for cRow in cPortfolio.get("rows", [])
                            ],
                        )
                        for cPortfolio in cAccount.get("portfolios", [])
                    ],
                )
                for cAccount in cData.get("accounts", [])
            ],
        )
