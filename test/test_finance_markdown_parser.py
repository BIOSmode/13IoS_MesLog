"""理财 Markdown 解析与渲染测试。"""

import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from modules.finance_drv import Account, DailyRecord, FinanceDrv, FinanceMarkdownParser, Portfolio, PositionRow


SAMPLE_MD = """# 2026-4-24

## 明月
### 老仓-100,000

| 板块   | 名称     | 操作  |      前 |   后 |  变动 | 备注  |
| --- | --- | --- | ---: | ---: | ---: | --- |
| 黄金白银 | 华富永鑫 | -- |   37,500 |   37,500 |    0.00% |  |
| 光伏 | 汇丰晋信 | -- |   12,500 |   12,500 |    0.00% |  |
|  | **持有** |  |   50,000 |   50,000 |    0.00% |  |
|  | **子弹** |  |   50,000 |   50,000 |    0.00% |  |
## 个人-50,000

| 板块    | 名称     | 操作     |      前 |   后 |  变动 | 备注             |
| --- | --- | --- | ---: | ---: | ---: | --- |
| AI 应用 | 永赢信息 | -1,000 |    5,000 |    4,000 | ==-2.00%== | 走势低迷 |
|  | **持有** |  |   35,590 |   34,590 | ==-2.00%== |  |
"""


class TestFinanceMarkdownParser(unittest.TestCase):
    """验证理财 Markdown 解析器。"""

    def test_parse_markdown_records(self):
        """验证 Markdown 可解析为结构化记录。"""
        cParser = FinanceMarkdownParser()
        cRecords = cParser.Parse(SAMPLE_MD)

        self.assertEqual(len(cRecords), 1)
        self.assertEqual(cRecords[0].date, "2026-4-24")
        self.assertEqual(len(cRecords[0].accounts), 2)

        cFirstAccount = cRecords[0].accounts[0]
        self.assertEqual(cFirstAccount.name, "明月")
        self.assertEqual(cFirstAccount.portfolios[0].name, "老仓")
        self.assertEqual(cFirstAccount.portfolios[0].total, 100000)
        self.assertEqual(cFirstAccount.portfolios[0].rows[0].sector, "黄金白银")
        self.assertEqual(cFirstAccount.portfolios[0].rows[0].after, 37500)
        self.assertTrue(cFirstAccount.portfolios[0].rows[-1].bSummary)

        cSecondAccount = cRecords[0].accounts[1]
        self.assertEqual(cSecondAccount.name, "个人")
        self.assertEqual(cSecondAccount.total, 50000)
        self.assertEqual(cSecondAccount.portfolios[0].rows[0].change, "-2.00%")

    def test_render_markdown_records(self):
        """验证结构化记录可渲染回 Markdown。"""
        cParser = FinanceMarkdownParser()
        cRecords = cParser.Parse(SAMPLE_MD)
        sOutput = cParser.Render(cRecords)

        self.assertIn("# 2026-4-24", sOutput)
        self.assertIn("### 老仓-100,000", sOutput)
        self.assertIn("| 黄金白银 | 华富永鑫 | -- | 37,500 | 37,500 | 0.00% |  |", sOutput)
        self.assertIn("| AI 应用 | 永赢信息 | -1,000 | 5,000 | 4,000 | -2.00% | 走势低迷 |", sOutput)

    def test_clone_latest_as_date_resets_to_new_day_initial_state(self):
        """验证复制新日期时上一日后值会成为新日期前值。"""
        cParser = FinanceMarkdownParser()
        cDrv = FinanceDrv.__new__(FinanceDrv)
        cDrv.cRecords = cParser.Parse(SAMPLE_MD)
        cDrv.cMeta = cDrv._DefaultMeta()
        cDrv.Save = lambda: None

        cRecord = cDrv.CloneLatestAsDate("2026-4-25")
        cFirstRow = cRecord.accounts[1].portfolios[0].rows[0]
        cSummaryRow = cRecord.accounts[1].portfolios[0].rows[1]

        self.assertEqual(cRecord.date, "2026-4-25")
        self.assertEqual(cFirstRow.before, 4000)
        self.assertEqual(cFirstRow.after, 4000)
        self.assertEqual(cFirstRow.action, "--")
        self.assertEqual(cFirstRow.change, "0.00%")
        self.assertEqual(cFirstRow.note, "")
        self.assertEqual(cSummaryRow.before, 34590)
        self.assertEqual(cSummaryRow.after, 34590)
        self.assertEqual(cSummaryRow.action, "")
        self.assertEqual(cSummaryRow.change, "0.00%")

    def test_recalculate_records_updates_after_change_hold_and_bullet(self):
        """验证生成预览前的数据重算规则。"""
        cDrv = FinanceDrv.__new__(FinanceDrv)
        cDrv.cRecords = [
            DailyRecord(
                date="2026-4-25",
                accounts=[
                    Account(
                        name="测试",
                        portfolios=[
                            Portfolio(
                                name="组合",
                                total=100000,
                                rows=[
                                    PositionRow(sector="黄金", name="A", action="+5,000", before=10000, after=0),
                                    PositionRow(sector="银行", name="B", action="--", before=20000, after=99999),
                                    PositionRow(name="持有", bSummary=True),
                                    PositionRow(name="子弹", bSummary=True),
                                ],
                            )
                        ],
                    )
                ],
            )
        ]

        cDrv.RecalculateRecords()
        cRows = cDrv.cRecords[0].accounts[0].portfolios[0].rows

        self.assertEqual(cRows[0].after, 15000)
        self.assertEqual(cRows[0].change, "==+5.00%==")
        self.assertEqual(cRows[1].after, 20000)
        self.assertEqual(cRows[1].change, "0.00%")
        self.assertEqual(cRows[2].before, 30000)
        self.assertEqual(cRows[2].after, 35000)
        self.assertEqual(cRows[2].change, "==+5.00%==")
        self.assertEqual(cRows[3].before, 70000)
        self.assertEqual(cRows[3].after, 65000)
        self.assertEqual(cRows[3].change, "==-5.00%==")


if __name__ == "__main__":
    unittest.main()
