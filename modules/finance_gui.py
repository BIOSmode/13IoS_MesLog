"""理财追踪页面 GUI。"""

from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QMenu,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from modules.finance_drv import FinanceDrv, PositionRow


THEME = {
    "bg": "#101113",
    "panel": "#17181b",
    "panel_alt": "#1d1f23",
    "panel_soft": "#23262b",
    "table_bg": "#231d17",
    "table_alt": "#2d251d",
    "table_summary": "#5c471a",
    "table_text": "#f4ead4",
    "table_text_soft": "#d3c6aa",
    "border": "#34383f",
    "text": "#f4ead4",
    "text_soft": "#c9bea5",
    "text_muted": "#9e937c",
    "accent": "#c8a44f",
    "accent_hover": "#ddb965",
    "accent_soft": "#5b4a20",
    "danger": "#a45c4b",
    "danger_hover": "#bb6b57",
    "success": "#7da06d",
    "selection": "#524116",
}


class PieChartWidget(QWidget):
    """根据持仓和子弹数据绘制饼状图。"""

    COLORS = [
        QColor("#ddb965"),
        QColor("#79a6d2"),
        QColor("#8ab57d"),
        QColor("#d08b6e"),
        QColor("#bda16d"),
        QColor("#6f9aa8"),
        QColor("#b18cc0"),
        QColor("#9a8d80"),
        QColor("#d3c2a0"),
    ]

    def __init__(self, parent=None):
        """初始化饼图控件。"""
        super().__init__(parent)
        self.cItems = []
        self.setMinimumSize(260, 220)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.setStyleSheet(
            f"""
            background: {THEME["panel_alt"]};
            border: 1px solid {THEME["accent_soft"]};
            border-radius: 10px;
            """
        )

    def SetItems(self, cItems):
        """设置饼图数据。"""
        self.cItems = [(sName, fValue) for sName, fValue in cItems if fValue > 0]
        self.update()

    def paintEvent(self, cEvent):
        """绘制饼图和图例。"""
        cPainter = QPainter(self)
        cPainter.setRenderHint(QPainter.Antialiasing)
        cPainter.setPen(QPen(QColor(THEME["accent_soft"]), 1))
        cPainter.setBrush(QColor(THEME["panel_alt"]))
        cPainter.drawRoundedRect(self.rect().adjusted(0, 0, -1, -1), 10, 10)
        cPainter.setPen(QColor(THEME["accent"]))
        cPainter.drawText(14, 22, "仓位占比")

        fTotal = sum(fValue for _, fValue in self.cItems)
        if fTotal <= 0:
            cPainter.setPen(QColor(THEME["text_muted"]))
            cPainter.drawText(self.rect(), Qt.AlignCenter, "暂无数据")
            return

        iLegendWidth = 120
        iPadding = 14
        iAvailableWidth = self.width() - iLegendWidth - iPadding * 3
        iAvailableHeight = self.height() - iPadding * 2 - 18
        iPieSize = max(10, min(iAvailableWidth, iAvailableHeight))
        iPieX = iPadding + max(0, (iAvailableWidth - iPieSize) // 2)
        iPieY = iPadding + 18 + max(0, (iAvailableHeight - iPieSize) // 2)
        cPieRect = self.rect().adjusted(iPieX, iPieY, -(self.width() - iPieX - iPieSize), -(self.height() - iPieY - iPieSize))
        iStart = 90 * 16
        for iIndex, (sName, fValue) in enumerate(self.cItems):
            iSpan = int(round(360 * 16 * fValue / fTotal))
            cPainter.setBrush(self.COLORS[iIndex % len(self.COLORS)])
            cPainter.setPen(QPen(QColor(THEME["panel_alt"]), 2))
            cPainter.drawPie(cPieRect, iStart, -iSpan)
            iStart -= iSpan

        iLegendX = self.width() - 106
        iLegendY = 38
        cPainter.setPen(QColor(THEME["text"]))
        for iIndex, (sName, fValue) in enumerate(self.cItems[:8]):
            cColor = self.COLORS[iIndex % len(self.COLORS)]
            cPainter.fillRect(iLegendX, iLegendY + iIndex * 22, 10, 10, cColor)
            fRatio = fValue / fTotal * 100
            sLabel = f"{sName} {fRatio:.0f}%"
            cPainter.drawText(iLegendX + 16, iLegendY + 10 + iIndex * 22, sLabel)


class FinancePage(QWidget):
    """理财记录查看、导入和同步页面。"""

    def __init__(self):
        """初始化页面。"""
        super().__init__()
        self.cDrv = FinanceDrv()
        self.cRecords = []
        self.cTableRowMap = {}
        self.cTablePortfolioMap = {}
        self.cSelectedTable = None
        self._InitUi()
        self._ApplyTheme()
        self.RefreshData()

    def _InitUi(self):
        """创建页面控件。"""
        cRootLayout = QVBoxLayout(self)

        self.cToolBar = QFrame()
        self.cToolBar.setObjectName("toolBarCard")
        self.cToolBar.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
        cToolLayout = QHBoxLayout(self.cToolBar)
        cToolLayout.setContentsMargins(8, 4, 8, 4)
        cToolLayout.setSpacing(6)
        self.cDateEdit = QLineEdit()
        self.cDateEdit.setObjectName("toolDateEdit")
        self.cDateEdit.setFixedHeight(30)
        self.cDateEdit.setPlaceholderText(self._TodayText())
        self.cImportBtn = QPushButton("导入 Obsidian")
        self.cPreviewBtn = QPushButton("生成同步预览")
        self.cNewDayBtn = QPushButton("复制最新为新日期")
        self.cAddRowBtn = QPushButton("新增行")
        self.cDelRowBtn = QPushButton("删除行")
        cDateLabel = QLabel("新日期")
        cDateLabel.setProperty("toolLabel", "true")
        self.cImportBtn.setProperty("role", "secondary")
        self.cPreviewBtn.setProperty("role", "primary")
        self.cNewDayBtn.setProperty("role", "secondary")
        self.cAddRowBtn.setProperty("role", "secondary")
        self.cDelRowBtn.setProperty("role", "danger")
        for cBtn in [self.cImportBtn, self.cPreviewBtn, self.cNewDayBtn, self.cAddRowBtn, self.cDelRowBtn]:
            cBtn.setFixedHeight(30)
        cToolLayout.addWidget(cDateLabel)
        cToolLayout.addWidget(self.cDateEdit)
        cToolLayout.addWidget(self.cNewDayBtn)
        cToolLayout.addWidget(self.cAddRowBtn)
        cToolLayout.addWidget(self.cDelRowBtn)
        cToolLayout.addStretch()
        cToolLayout.addWidget(self.cImportBtn)
        cToolLayout.addWidget(self.cPreviewBtn)
        cToolWrapLayout = QHBoxLayout()
        cToolWrapLayout.addWidget(self.cToolBar, 0, Qt.AlignLeft)
        cToolWrapLayout.addStretch()
        cRootLayout.addLayout(cToolWrapLayout)

        self.cSplitter = QSplitter(Qt.Horizontal)
        self.cDateList = QListWidget()
        self.cDateList.setObjectName("dateList")
        self.cDateList.setContextMenuPolicy(Qt.CustomContextMenu)
        self.cSplitter.addWidget(self.cDateList)

        self.cScrollArea = QScrollArea()
        self.cScrollArea.setWidgetResizable(True)
        self.cScrollArea.setObjectName("contentScroll")
        self.cContent = QWidget()
        self.cContent.setObjectName("contentRoot")
        self.cContentLayout = QVBoxLayout(self.cContent)
        self.cContentLayout.setAlignment(Qt.AlignTop)
        self.cScrollArea.setWidget(self.cContent)
        self.cSplitter.addWidget(self.cScrollArea)
        self.cSplitter.setSizes([220, 980])
        cRootLayout.addWidget(self.cSplitter)

        self.cImportBtn.clicked.connect(self.ImportObsidian)
        self.cPreviewBtn.clicked.connect(self.BuildPreview)
        self.cNewDayBtn.clicked.connect(self.CloneLatest)
        self.cAddRowBtn.clicked.connect(self.AddRow)
        self.cDelRowBtn.clicked.connect(self.DelRow)
        self.cDateList.currentRowChanged.connect(self.RefreshTables)
        self.cDateList.customContextMenuRequested.connect(self.ShowDateContextMenu)

    def RefreshData(self):
        """刷新所有记录。"""
        self.cRecords = self.cDrv.GetRecords()
        self.cDateList.clear()
        for cRecord in self.cRecords:
            self.cDateList.addItem(cRecord.date)
        if self.cRecords:
            self.cDateList.setCurrentRow(0)
        else:
            self.RefreshTables()

    def _ApplyTheme(self):
        """应用黑金主题样式。"""
        self.setStyleSheet(
            f"""
            QWidget {{
                background: {THEME["bg"]};
                color: {THEME["text"]};
            }}
            QLabel {{
                color: {THEME["text"]};
            }}
            QFrame#toolBarCard {{
                background: {THEME["bg"]};
                border: 1px solid {THEME["accent_soft"]};
                border-radius: 10px;
            }}
            QLabel[toolLabel="true"] {{
                color: {THEME["text_muted"]};
                font-size: 12px;
                padding: 0 2px 0 2px;
            }}
            QLineEdit {{
                background: {THEME["panel_alt"]};
                color: {THEME["text"]};
                border: 1px solid {THEME["border"]};
                border-radius: 6px;
                padding: 4px 10px;
                selection-background-color: {THEME["selection"]};
            }}
            QLineEdit#toolDateEdit {{
                background: {THEME["panel"]};
                color: {THEME["text"]};
                border: 1px solid {THEME["accent_soft"]};
            }}
            QLineEdit:focus {{
                border: 1px solid {THEME["accent"]};
            }}
            QPushButton {{
                background: {THEME["panel_soft"]};
                color: {THEME["text"]};
                border: 1px solid {THEME["border"]};
                border-radius: 7px;
                padding: 3px 12px;
            }}
            QPushButton:hover {{
                border: 1px solid {THEME["accent"]};
                color: {THEME["accent_hover"]};
            }}
            QPushButton[role="primary"] {{
                background: {THEME["accent"]};
                color: #15120c;
                border: 1px solid {THEME["accent_hover"]};
                font-weight: 600;
            }}
            QPushButton[role="primary"]:hover {{
                background: {THEME["accent_hover"]};
                color: #15120c;
            }}
            QPushButton[role="danger"] {{
                background: {THEME["danger"]};
                color: {THEME["text"]};
                border: 1px solid {THEME["danger_hover"]};
            }}
            QPushButton[role="danger"]:hover {{
                background: {THEME["danger_hover"]};
                color: #fff4ef;
            }}
            QListWidget#dateList {{
                background: {THEME["panel"]};
                border: 1px solid {THEME["border"]};
                border-radius: 10px;
                padding: 6px;
                outline: 0;
            }}
            QListWidget#dateList::item {{
                background: transparent;
                color: {THEME["text_soft"]};
                border: 1px solid transparent;
                border-radius: 6px;
                padding: 8px 10px;
                margin: 2px 0;
            }}
            QListWidget#dateList::item:hover {{
                background: {THEME["panel_soft"]};
                color: {THEME["text"]};
            }}
            QListWidget#dateList::item:selected {{
                background: {THEME["selection"]};
                color: {THEME["accent_hover"]};
                border: 1px solid {THEME["accent"]};
            }}
            QScrollArea#contentScroll {{
                background: transparent;
                border: none;
            }}
            QWidget#contentRoot {{
                background: {THEME["bg"]};
            }}
            QMenu {{
                background: {THEME["panel"]};
                color: {THEME["text"]};
                border: 1px solid {THEME["border"]};
                padding: 6px;
            }}
            QMenu::item {{
                padding: 8px 18px;
                border-radius: 5px;
            }}
            QMenu::item:selected {{
                background: {THEME["selection"]};
                color: {THEME["accent_hover"]};
            }}
            QScrollBar:vertical {{
                background: {THEME["panel"]};
                width: 12px;
                margin: 0;
            }}
            QScrollBar::handle:vertical {{
                background: {THEME["panel_soft"]};
                border-radius: 6px;
                min-height: 24px;
            }}
            QScrollBar::handle:vertical:hover {{
                background: {THEME["accent_soft"]};
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                height: 0px;
            }}
            """
        )

    def _ApplyDialogTheme(self, cWidget):
        """给弹窗应用黑金主题。"""
        cWidget.setStyleSheet(
            f"""
            QWidget {{
                background: {THEME["panel"]};
                color: {THEME["text"]};
            }}
            QLabel {{
                color: {THEME["text"]};
            }}
            QTextEdit {{
                background: {THEME["panel_alt"]};
                color: {THEME["text"]};
                border: 1px solid {THEME["border"]};
                border-radius: 8px;
                selection-background-color: {THEME["selection"]};
            }}
            QPushButton {{
                background: {THEME["panel_soft"]};
                color: {THEME["text"]};
                border: 1px solid {THEME["border"]};
                border-radius: 7px;
                padding: 8px 14px;
            }}
            QPushButton:hover {{
                border: 1px solid {THEME["accent"]};
                color: {THEME["accent_hover"]};
            }}
            QPushButton[role="primary"] {{
                background: {THEME["accent"]};
                color: #15120c;
                border: 1px solid {THEME["accent_hover"]};
                font-weight: 600;
            }}
            QPushButton[role="danger"] {{
                background: {THEME["danger"]};
                color: {THEME["text"]};
                border: 1px solid {THEME["danger_hover"]};
            }}
            """
        )

    def _ShowInfo(self, sTitle, sText):
        """显示信息弹窗。"""
        cMsgBox = QMessageBox(self)
        cMsgBox.setWindowTitle(sTitle)
        cMsgBox.setIcon(QMessageBox.Information)
        cMsgBox.setText(sText)
        self._ApplyDialogTheme(cMsgBox)
        cMsgBox.exec()

    def _ShowWarning(self, sTitle, sText):
        """显示警告弹窗。"""
        cMsgBox = QMessageBox(self)
        cMsgBox.setWindowTitle(sTitle)
        cMsgBox.setIcon(QMessageBox.Warning)
        cMsgBox.setText(sText)
        self._ApplyDialogTheme(cMsgBox)
        cMsgBox.exec()

    def _ShowError(self, sTitle, sText):
        """显示错误弹窗。"""
        cMsgBox = QMessageBox(self)
        cMsgBox.setWindowTitle(sTitle)
        cMsgBox.setIcon(QMessageBox.Critical)
        cMsgBox.setText(sText)
        self._ApplyDialogTheme(cMsgBox)
        cMsgBox.exec()

    def _AskQuestion(self, sTitle, sText):
        """显示确认弹窗。"""
        cMsgBox = QMessageBox(self)
        cMsgBox.setWindowTitle(sTitle)
        cMsgBox.setIcon(QMessageBox.Question)
        cMsgBox.setText(sText)
        cYesBtn = cMsgBox.addButton("确认", QMessageBox.AcceptRole)
        cYesBtn.setProperty("role", "primary")
        cNoBtn = cMsgBox.addButton("取消", QMessageBox.RejectRole)
        self._ApplyDialogTheme(cMsgBox)
        cMsgBox.exec()
        return cMsgBox.clickedButton() == cYesBtn

    def ImportObsidian(self):
        """从 Obsidian 文档导入记录。"""
        try:
            iCount = self.cDrv.ImportFromMarkdown()
            self.RefreshData()
            self._ShowInfo("导入完成", f"已导入 {iCount} 天记录")
        except Exception as cErr:
            if "未同步修改" in str(cErr):
                if self._AskQuestion("本地修改未同步", "本地存在未同步修改，是否强制从 Obsidian 导入并覆盖本地数据？"):
                    iCount = self.cDrv.ImportFromMarkdown(bForce=True)
                    self.RefreshData()
                    self._ShowInfo("导入完成", f"已导入 {iCount} 天记录")
                    return
            self._ShowError("导入失败", str(cErr))

    def BuildPreview(self):
        """生成同步预览文件。"""
        try:
            cPath = self.cDrv.BuildMarkdownPreview()
            sContent = cPath.read_text(encoding="utf-8")
            self._ShowPreviewDialog(cPath, sContent)
        except Exception as cErr:
            self._ShowError("预览失败", str(cErr))

    def SyncPreview(self):
        """确认后将预览文件同步到 Obsidian。"""
        self._RunSyncFlow()

    def _RunSyncFlow(self):
        """执行同步流程，成功时返回 True。"""
        cReport = self.cDrv.CheckObsidianConflict()
        if cReport.bHasConflict:
            self._HandleSyncConflict(cReport)
            return False
        if not self._AskQuestion("确认同步", "确认用预览文件覆盖 Obsidian 文档？覆盖前会自动备份。"):
            return False
        try:
            self.cDrv.SyncPreviewToObsidian()
            self._ShowInfo("同步完成", "已同步到 Obsidian")
            return True
        except Exception as cErr:
            self._ShowError("同步失败", str(cErr))
            return False

    def CloneLatest(self):
        """复制最新记录作为新日期。"""
        sDate = self.cDateEdit.text().strip()
        if not sDate:
            sDate = self._TodayText()
            self.cDateEdit.setText(sDate)
        try:
            if self.cDrv.HasDate(sDate):
                sMode = self._AskCloneMode(sDate)
                if sMode == "cancel":
                    return
                self.cDrv.CloneLatestAsDate(sDate, sMode=sMode)
            else:
                self.cDrv.CloneLatestAsDate(sDate)
            self.RefreshData()
        except Exception as cErr:
            self._ShowError("新增失败", str(cErr))

    def ShowDateContextMenu(self, cPos):
        """显示日期列表右键菜单。"""
        cItem = self.cDateList.itemAt(cPos)
        if cItem is None:
            return
        self.cDateList.setCurrentItem(cItem)
        cMenu = QMenu(self)
        cDeleteAction = cMenu.addAction("删除该日期")
        cAction = cMenu.exec(self.cDateList.mapToGlobal(cPos))
        if cAction == cDeleteAction:
            self.DeleteSelectedDate()

    def DeleteSelectedDate(self):
        """删除当前选中日期。"""
        cItem = self.cDateList.currentItem()
        if cItem is None:
            return
        sDate = cItem.text().strip()
        if not self._AskQuestion(
            "确认删除日期",
            f"确认删除日期 {sDate} 的本地记录？\n删除后需要重新生成同步预览并确认同步，Obsidian 原文档才会真正删除该日期。",
        ):
            return
        if not self.cDrv.DeleteRecordByDate(sDate):
            self._ShowWarning("删除失败", f"未找到日期 {sDate} 的记录")
            return
        self.RefreshData()

    def AddRow(self):
        """在当前组合表格新增一条普通持仓行。"""
        cPortfolio = self._SelectedPortfolio()
        if cPortfolio is None:
            cPortfolio = self._FirstPortfolio()
        if cPortfolio is None:
            self._ShowWarning("无法新增", "当前日期没有可用仓位")
            return
        iInsert = len(cPortfolio.rows)
        for iIndex, cRow in enumerate(cPortfolio.rows):
            if cRow.bSummary:
                iInsert = iIndex
                break
        cPortfolio.rows.insert(iInsert, PositionRow())
        self.cDrv.MarkLocalChanged()
        self.RefreshTables()

    def DelRow(self):
        """删除当前选择的普通持仓行。"""
        cMap = self._SelectedRowMap()
        if cMap is None:
            return
        cPortfolio, cRow = cMap
        if cRow.bSummary:
            self._ShowWarning("无法删除", "汇总行不能删除")
            return
        cPortfolio.rows.remove(cRow)
        self.cDrv.MarkLocalChanged()
        self.RefreshTables()

    def SaveCell(self, cItem):
        """保存表格编辑内容到本地数据。"""
        cTable = self.sender()
        cMap = self._SelectedRowMap(cItem.row(), cTable)
        if cMap is None:
            return
        _, cRow = cMap
        if cRow.bSummary:
            return

        iCol = cItem.column()
        sText = cItem.text().strip()
        if iCol == 0:
            cRow.sector = sText
        elif iCol == 1:
            cRow.name = sText
        elif iCol == 2:
            cRow.action = sText
        elif iCol == 3:
            cRow.before = self._ParseAmount(sText)
        elif iCol == 4:
            cRow.after = self._ParseAmount(sText)
        elif iCol == 5:
            cRow.change = sText
        elif iCol == 6:
            cRow.note = sText
        else:
            return
        self.cDrv.MarkLocalChanged()
        self._UpdatePieForTable(cTable)

    def RefreshTables(self):
        """按账户和仓位刷新多个独立表格。"""
        self._ClearContent()
        self.cTableRowMap = {}
        self.cTablePortfolioMap = {}
        self.cSelectedTable = None

        cRecord = self._CurrentRecord()
        if cRecord is None:
            self.cContentLayout.addWidget(QLabel("暂无记录"))
            return

        for cAccount in cRecord.accounts:
            for cPortfolio in cAccount.portfolios:
                self._AddPortfolioSection(cAccount, cPortfolio)

    def _AddPortfolioSection(self, cAccount, cPortfolio):
        """新增一个账户-仓位独立展示区。"""
        cSection = QFrame()
        cSection.setProperty("sectionCard", "true")
        cSection.setStyleSheet(
            f"""
            QFrame[sectionCard="true"] {{
                background: {THEME["panel"]};
                border: 1px solid {THEME["accent_soft"]};
                border-radius: 10px;
            }}
            QLabel[sectionTitle="true"] {{
                color: {THEME["accent"]};
                font-size: 15px;
                font-weight: 500;
                padding: 2px 0 6px 0;
            }}
            """
        )
        cSectionLayout = QVBoxLayout(cSection)

        sTitle = f"{cAccount.name}"
        if cPortfolio.name != "默认":
            sTitle += f" - {cPortfolio.name}"
        fTotal = cPortfolio.total or cAccount.total
        if fTotal:
            sTitle += f" / {self._FmtAmount(fTotal)}"
        cTitle = QLabel(sTitle)
        cTitle.setProperty("sectionTitle", "true")
        cSectionLayout.addWidget(cTitle)

        cBodyLayout = QHBoxLayout()
        cTable = self._BuildPortfolioTable(cPortfolio)
        cPie = PieChartWidget()
        cPie.SetItems(self._BuildPieItems(cPortfolio))
        cTable.cPieChart = cPie
        cBodyLayout.addWidget(cTable, 1)
        cBodyLayout.addWidget(cPie)
        cSectionLayout.addLayout(cBodyLayout)
        self.cContentLayout.addWidget(cSection)

    def _ShowPreviewDialog(self, cPath, sContent):
        """显示同步预览内容。"""
        cDialog = QDialog(self)
        cDialog.setWindowTitle("同步预览")
        cDialog.resize(980, 720)
        self._ApplyDialogTheme(cDialog)

        cLayout = QVBoxLayout(cDialog)
        cPathLabel = QLabel(f"预览文件: {cPath}")
        cPathLabel.setTextInteractionFlags(Qt.TextSelectableByMouse)
        cLayout.addWidget(cPathLabel)

        cTextEdit = QTextEdit()
        cTextEdit.setReadOnly(True)
        cTextEdit.setPlainText(sContent)
        cTextEdit.setLineWrapMode(QTextEdit.NoWrap)
        cLayout.addWidget(cTextEdit)

        cButtonLayout = QHBoxLayout()
        cButtonLayout.addStretch()
        cSyncBtn = QPushButton("确认同步")
        cSyncBtn.setProperty("role", "primary")
        cSyncBtn.clicked.connect(lambda: self._SyncFromPreviewDialog(cDialog))
        cButtonLayout.addWidget(cSyncBtn)
        cCloseBtn = QPushButton("关闭")
        cCloseBtn.clicked.connect(cDialog.accept)
        cButtonLayout.addWidget(cCloseBtn)
        cLayout.addLayout(cButtonLayout)

        cDialog.exec()

    def _SyncFromPreviewDialog(self, cDialog):
        """从预览弹窗触发同步，成功后关闭弹窗。"""
        if self._RunSyncFlow():
            cDialog.accept()

    def _AskCloneMode(self, sDate):
        """询问已有日期的复制处理方式。"""
        cMsgBox = QMessageBox(self)
        cMsgBox.setWindowTitle("目标日期已存在")
        cMsgBox.setIcon(QMessageBox.Warning)
        cMsgBox.setText(f"{sDate} 已存在记录，选择如何处理。")
        cOverwriteBtn = cMsgBox.addButton("覆盖", QMessageBox.AcceptRole)
        cOverwriteBtn.setProperty("role", "primary")
        cMergeBtn = cMsgBox.addButton("合并", QMessageBox.ActionRole)
        cCancelBtn = cMsgBox.addButton("取消", QMessageBox.RejectRole)
        self._ApplyDialogTheme(cMsgBox)
        cMsgBox.exec()
        cClicked = cMsgBox.clickedButton()
        if cClicked == cOverwriteBtn:
            return "overwrite"
        if cClicked == cMergeBtn:
            return "merge"
        return "cancel"

    def _HandleSyncConflict(self, cReport):
        """处理同步前冲突。"""
        cMsgBox = QMessageBox(self)
        cMsgBox.setWindowTitle("检测到同步冲突")
        cMsgBox.setIcon(QMessageBox.Warning)
        cMsgBox.setText("Obsidian 文档在导入后发生了变化。")
        cMsgBox.setInformativeText(self._FormatConflictReport(cReport))
        cImportBtn = cMsgBox.addButton("重新导入 Obsidian", QMessageBox.AcceptRole)
        cImportBtn.setProperty("role", "primary")
        cPreviewBtn = cMsgBox.addButton("保留本地并重新生成预览", QMessageBox.ActionRole)
        cCancelBtn = cMsgBox.addButton("取消", QMessageBox.RejectRole)
        self._ApplyDialogTheme(cMsgBox)
        cMsgBox.exec()
        cClicked = cMsgBox.clickedButton()
        if cClicked == cImportBtn:
            iCount = self.cDrv.ImportFromMarkdown(bForce=True)
            self.RefreshData()
            self._ShowInfo("导入完成", f"已导入 {iCount} 天记录")
            return
        if cClicked == cPreviewBtn:
            cPath = self.cDrv.BuildMarkdownPreview()
            sContent = cPath.read_text(encoding="utf-8")
            self._ShowPreviewDialog(cPath, sContent)
            return
        if cClicked == cCancelBtn:
            return

    def _FormatConflictReport(self, cReport):
        """格式化冲突摘要。"""
        cLines = []
        for cItem in cReport.items[:8]:
            cLines.append(f"- {cItem.key}")
            if cItem.note:
                cLines.append(f"  {cItem.note}")
        if len(cReport.items) > 8:
            cLines.append(f"- 其余 {len(cReport.items) - 8} 项未展开")
        return "\n".join(cLines)

    def _BuildPortfolioTable(self, cPortfolio):
        """创建单个组合的持仓表格。"""
        cTable = QTableWidget(0, 7)
        cTable.setObjectName("portfolioTable")
        cTable.setHorizontalHeaderLabels(["板块", "名称", "操作", "前", "后", "变动", "备注"])
        cTable.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        cTable.setMinimumHeight(120)
        cTable.setAlternatingRowColors(True)
        cTable.setStyleSheet(
            f"""
            QTableWidget#portfolioTable {{
                background: {THEME["table_bg"]};
                alternate-background-color: {THEME["table_alt"]};
                color: {THEME["table_text"]};
                border: 1px solid {THEME["accent_soft"]};
                border-radius: 8px;
                gridline-color: {THEME["border"]};
                selection-background-color: {THEME["accent"]};
                selection-color: #1b160f;
            }}
            QTableWidget#portfolioTable::item {{
                padding: 4px 6px;
            }}
            QTableWidget#portfolioTable::item:selected {{
                background: {THEME["accent"]};
                color: #1b160f;
            }}
            QTableWidget#portfolioTable QTableCornerButton::section {{
                background: {THEME["panel"]};
                border: 1px solid {THEME["accent_soft"]};
            }}
            QHeaderView::section {{
                background: {THEME["panel"]};
                color: {THEME["accent"]};
                border: 1px solid {THEME["accent_soft"]};
                padding: 6px 4px;
                font-weight: 600;
            }}
            """
        )
        cTable.itemChanged.connect(self.SaveCell)
        cTable.itemSelectionChanged.connect(lambda cTable=cTable: self._SetSelectedTable(cTable))
        cTable.cellClicked.connect(lambda iRow, iCol, cTable=cTable: self._SetSelectedTable(cTable))

        self.cTableRowMap[cTable] = []
        self.cTablePortfolioMap[cTable] = cPortfolio
        cTable.blockSignals(True)
        for cRow in cPortfolio.rows:
            self.cTableRowMap[cTable].append((cPortfolio, cRow))
            iRow = cTable.rowCount()
            cTable.insertRow(iRow)
            cValues = [
                cRow.sector,
                cRow.name,
                cRow.action,
                self._FmtAmount(cRow.before),
                self._FmtAmount(cRow.after),
                cRow.change,
                cRow.note,
            ]
            for iCol, sValue in enumerate(cValues):
                cItem = QTableWidgetItem(sValue)
                if cRow.bSummary:
                    cItem.setFlags(cItem.flags() & ~Qt.ItemIsEditable)
                    cItem.setForeground(QColor(THEME["table_text"]))
                    cItem.setBackground(QColor(THEME["table_summary"]))
                    cFont = QFont()
                    cFont.setBold(True)
                    cItem.setFont(cFont)
                else:
                    cItem.setForeground(QColor(THEME["table_text"]))
                    cBg = THEME["table_bg"] if iRow % 2 == 0 else THEME["table_alt"]
                    cItem.setBackground(QColor(cBg))
                cTable.setItem(iRow, iCol, cItem)
        cTable.blockSignals(False)
        cTable.resizeColumnsToContents()
        cTable.setFixedHeight(min(420, 70 + max(3, cTable.rowCount()) * 30))
        return cTable

    def _BuildPieItems(self, cPortfolio):
        """从组合持仓行生成饼图数据。"""
        cItems = []
        for cRow in cPortfolio.rows:
            if cRow.bSummary:
                if cRow.name == "子弹":
                    cItems.append(("子弹", cRow.after))
                continue
            sName = cRow.sector or cRow.name or "未命名"
            cItems.append((sName, cRow.after))
        return cItems

    def _UpdatePieForTable(self, cTable):
        """更新表格旁边的饼图。"""
        if cTable is None or not hasattr(cTable, "cPieChart"):
            return
        cPortfolio = self.cTablePortfolioMap.get(cTable)
        if cPortfolio is not None:
            cTable.cPieChart.SetItems(self._BuildPieItems(cPortfolio))

    def _SetSelectedTable(self, cTable):
        """记录当前操作的组合表格。"""
        self.cSelectedTable = cTable

    def _ClearContent(self):
        """清空右侧内容区。"""
        while self.cContentLayout.count():
            cItem = self.cContentLayout.takeAt(0)
            cWidget = cItem.widget()
            if cWidget is not None:
                cWidget.deleteLater()

    def _CurrentRecord(self):
        """获取当前选择日期记录。"""
        iRow = self.cDateList.currentRow()
        if iRow < 0 or iRow >= len(self.cRecords):
            return None
        return self.cRecords[iRow]

    def _SelectedRowMap(self, iRow=None, cTable=None):
        """获取当前选中表格行对应的仓位和持仓行。"""
        if cTable is None:
            cTable = self.cSelectedTable
        if cTable is None:
            return None
        if iRow is None:
            iRow = cTable.currentRow()
        cRows = self.cTableRowMap.get(cTable, [])
        if iRow < 0 or iRow >= len(cRows):
            return None
        return cRows[iRow]

    def _SelectedPortfolio(self):
        """获取当前选中表格对应仓位。"""
        if self.cSelectedTable is None:
            return None
        return self.cTablePortfolioMap.get(self.cSelectedTable)

    def _FirstPortfolio(self):
        """获取当前日期的第一个仓位。"""
        cRecord = self._CurrentRecord()
        if cRecord is None:
            return None
        for cAccount in cRecord.accounts:
            if cAccount.portfolios:
                return cAccount.portfolios[0]
        return None

    def _FmtAmount(self, fValue):
        """格式化表格金额。"""
        if float(fValue).is_integer():
            return f"{int(fValue):,}"
        return f"{fValue:,.2f}"

    def _ParseAmount(self, sValue):
        """解析用户输入金额。"""
        sValue = sValue.replace(",", "").strip()
        if not sValue:
            return 0.0
        try:
            return float(sValue)
        except ValueError:
            return 0.0

    def _TodayText(self):
        """获取今天日期文本。"""
        cToday = datetime.now()
        return f"{cToday.year}-{cToday.month}-{cToday.day}"
