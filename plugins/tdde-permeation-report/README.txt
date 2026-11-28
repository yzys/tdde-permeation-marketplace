在 WorkBuddy 里点「添加技能」→「上传技能」，选择桌面上的 tdde-permeation-report.zip。压缩包里只有一层 tdde-permeation-report 目录，根上有 SKILL.md，版本号是 v1.0.0。

不要再复制到其他 agent。

导入后立刻引导配置 MCP，不要留到第一次出报告。向用户要 MCP 地址和 API Key，配置名固定为 tdde，只写在这个 agent 里。地址和 Key 另外记在该用户主目录的 .tdde-ivpt\mcp.json。

在技能目录执行：
python scripts/tdde_report.py self-check
python scripts/tdde_report.py setup --url 地址 --key Key

setup 成功后才算安装完成。这是 TDDE 5.1 四页报告：猪皮预测、猪皮实测换人皮、靶点排序、结构优化。分子图和页面都在本地生成。

之后由这个 agent 执行：
python scripts/tdde_report.py report --smiles SMILES --form 半固体 --conc 5 --out 报告.html

有猪皮实测稳态通量时加上 --obs-jss 数值。详细步骤见 SKILL.md。
