"""理财冲突检测与合并测试。"""

import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from modules.finance_drv import Account, DailyRecord, FinanceDrv, FinanceMarkdownParser, Portfolio, PositionRow


def BuildRecord(sDate, fHoldAfter=10000, sName="A", sAction="--"):
    """构造测试记录。"""
    return DailyRecord(
        date=sDate,
        accounts=[
            Account(
                name="测试账户",
                portfolios=[
                    Portfolio(
                        name="组合",
                        total=50000,
                        rows=[
                            PositionRow(sector="黄金", name=sName, action=sAction, before=10000, after=fHoldAfter),
                            PositionRow(name="持有", before=10000, after=fHoldAfter, bSummary=True),
                            PositionRow(name="子弹", before=40000, after=50000 - fHoldAfter, bSummary=True),
                        ],
                    )
                ],
            )
        ],
    )


class TestFinanceConflictMerge(unittest.TestCase):
    """验证冲突检测与合并逻辑。"""

    def test_clone_latest_creates_new_date_when_missing(self):
        """目标日期不存在时，直接复制。"""
        cDrv = FinanceDrv.__new__(FinanceDrv)
        cDrv.cRecords = [BuildRecord("2026-4-24", 12000)]
        cDrv.cMeta = cDrv._DefaultMeta()
        cDrv.Save = lambda: None

        cRecord = cDrv.CloneLatestAsDate("2026-4-25")
        self.assertEqual(cRecord.date, "2026-4-25")
        self.assertTrue(cDrv.HasDate("2026-4-25"))
        self.assertTrue(cDrv.cMeta["bHasUnsyncedChanges"])

    def test_clone_latest_cancel_keeps_existing_record(self):
        """目标日期存在且取消时，不修改数据。"""
        cDrv = FinanceDrv.__new__(FinanceDrv)
        cDrv.cRecords = [BuildRecord("2026-4-25", 13000), BuildRecord("2026-4-24", 12000)]
        cDrv.cMeta = cDrv._DefaultMeta()
        cDrv.Save = lambda: None

        cRecord = cDrv.CloneLatestAsDate("2026-4-25", sMode="cancel")
        self.assertIsNone(cRecord)
        self.assertEqual(cDrv.GetRecordByDate("2026-4-25").accounts[0].portfolios[0].rows[0].after, 13000)

    def test_clone_latest_merge_appends_missing_rows(self):
        """目标日期存在且合并时，追加缺失普通行。"""
        cLatest = BuildRecord("2026-4-26", 12000, sName="A")
        cLatest.accounts[0].portfolios[0].rows.insert(1, PositionRow(sector="银行", name="B", action="--", before=5000, after=5000))
        cExisting = BuildRecord("2026-4-25", 13000, sName="A")

        cDrv = FinanceDrv.__new__(FinanceDrv)
        cDrv.cRecords = [cLatest, cExisting]
        cDrv.cMeta = cDrv._DefaultMeta()
        cDrv.Save = lambda: None

        cMerged = cDrv.CloneLatestAsDate("2026-4-25", sMode="merge")
        cRows = [cRow for cRow in cMerged.accounts[0].portfolios[0].rows if not cRow.bSummary]
        self.assertEqual(len(cRows), 2)
        self.assertEqual(cRows[0].name, "A")
        self.assertEqual(cRows[1].name, "B")

    def test_check_obsidian_conflict_detects_changed_source(self):
        """Obsidian 内容变化时返回冲突报告。"""
        cDrv = FinanceDrv.__new__(FinanceDrv)
        cDrv.cParser = FinanceMarkdownParser()
        cDrv.cConfig = type("C", (), {"Get": lambda self, key: self.path})()
        cDrv.cRecords = [BuildRecord("2026-4-24", 12000)]
        cDrv.cMeta = cDrv._DefaultMeta()
        cDrv.cMeta["sourceHash"] = "stale"

        with tempfile.TemporaryDirectory() as sTempDir:
            cPath = Path(sTempDir) / "obsidian.md"
            cPath.write_text(
                "# 2026-4-24\n\n## 测试账户\n### 组合-50,000\n| 板块 | 名称 | 操作 | 前 | 后 | 变动 | 备注 |\n| --- | --- | --- | ---: | ---: | ---: | --- |\n| 黄金 | A | -- | 10,000 | 11,000 | ==+2.00%== |  |\n|  | **持有** |  | 10,000 | 11,000 | ==+2.00%== |  |\n|  | **子弹** |  | 40,000 | 39,000 | ==-2.00%== |  |\n",
                encoding="utf-8",
            )
            cDrv.cConfig.path = str(cPath)
            cReport = cDrv.CheckObsidianConflict()

        self.assertTrue(cReport.bHasConflict)
        self.assertTrue(len(cReport.items) >= 1)

    def test_delete_record_by_date_marks_unsynced_changes(self):
        """删除日期后应标记本地未同步。"""
        cDrv = FinanceDrv.__new__(FinanceDrv)
        cDrv.cRecords = [BuildRecord("2026-4-24", 12000), BuildRecord("2026-4-25", 13000)]
        cDrv.cMeta = cDrv._DefaultMeta()
        cDrv.Save = lambda: None

        bDeleted = cDrv.DeleteRecordByDate("2026-4-24")

        self.assertTrue(bDeleted)
        self.assertFalse(cDrv.HasDate("2026-4-24"))
        self.assertTrue(cDrv.cMeta["bHasUnsyncedChanges"])

    def test_delete_record_by_date_returns_false_when_missing(self):
        """删除不存在日期时返回 False。"""
        cDrv = FinanceDrv.__new__(FinanceDrv)
        cDrv.cRecords = [BuildRecord("2026-4-24", 12000)]
        cDrv.cMeta = cDrv._DefaultMeta()
        cDrv.Save = lambda: None

        bDeleted = cDrv.DeleteRecordByDate("2026-4-26")

        self.assertFalse(bDeleted)
        self.assertEqual(len(cDrv.cRecords), 1)

    def test_deleted_date_disappears_from_preview_render(self):
        """删除日期后，预览内容不再包含该日期。"""
        cDrv = FinanceDrv.__new__(FinanceDrv)
        cDrv.cParser = FinanceMarkdownParser()
        cDrv.cRecords = [BuildRecord("2026-4-24", 12000), BuildRecord("2026-4-25", 13000)]
        cDrv.cMeta = cDrv._DefaultMeta()
        cDrv.Save = lambda: None

        cDrv.DeleteRecordByDate("2026-4-24")
        sContent = cDrv.cParser.Render(cDrv.cRecords)

        self.assertNotIn("# 2026-4-24", sContent)
        self.assertIn("# 2026-4-25", sContent)


if __name__ == "__main__":
    unittest.main()
