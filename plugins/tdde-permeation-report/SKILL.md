---
name: tdde-permeation-report
description: 连接 TDDE 5.1 MCP 取猪皮预测、猪皮换人皮、靶点排序和结构优化数据，在本地画分子图并按四页工作台生成透皮报告 HTML。导入本技能时必须立刻向用户索取 MCP 地址和 API Key，配置名固定为 tdde。用户提到透皮报告、渗透报告、TDDE 报告或 IVPT 报告时使用。只翻译或闲聊时不使用。
version: v1.0.0
display_name: TDDE 透皮报告
---

# TDDE 5.1 透皮报告

本套件自己连接 MCP，只取 JSON。四页 HTML 用 template/index.html 里的同一套页面脚本在本地生成，分子图用 scripts/mol_svg.py 在本地绘制。不要向 MCP 要整页 HTML。

预测值不能替代实测 IVPT。返回里有 warnings、disclaimer，或可信度偏低时，在回复里说明。

## 何时使用

用户要透皮报告、渗透报告、TDDE 报告、IVPT 报告，或给出 SMILES 要求出这四页结果时。

## 安装时必须先做

导入本技能后，先完成下面几步，再告诉用户安装完成。不要把配置留到以后出报告时。

1. 不要把本技能复制到其他 agent。它只留在当前导入它的 agent 里。
2. 进入本技能目录，执行 python scripts/tdde_report.py self-check。脚本按当前系统和 Python 版本安装 numpy、rdkit、httpx2。
3. self-check 结束后，立刻向当前用户询问 MCP 地址和 API Key，并说明配置名是 tdde。不要等用户提出要报告。地址没有路径时脚本会补上 /mcp。
4. 拿到地址和 Key 后，立刻执行 python scripts/tdde_report.py setup --url 地址 --key Key。initialize 成功后，只在当前这个 agent 写入名为 tdde 的 MCP，并保存到该用户主目录的 .tdde-ivpt/mcp.json。
5. setup 成功后，再告诉用户：技能已安装，MCP 配置名 tdde 已写入当前 agent。若用户当时没给地址或 Key，安装不算完成，下一条回复继续追问，不要改去出报告。

## 出报告

1. 执行 python scripts/tdde_report.py report --smiles SMILES --form 半固体 --subform 默认 --conc 5 --mode 有限 --prep full_thickness --thickness 1000 --target systemic --title 名称 --out 报告.html。多个 SMILES 放在 --smiles 里，用换行、逗号或分号分隔。排序用全部，预测和结构优化用第一个。
2. 可选参数：--q1 处方辅料、--enhancers 促渗机制、--measured-logs 实测 logS、--wetlab 实测表观 logKp、--area 涂抹面积、--cl 清除率、--top-k 优化方案数。
3. 用户给出猪皮实测稳态通量时，加上 --obs-jss 数值，可选 --obs-ret、--src-prep、--src-thickness、--dst-prep、--dst-thickness。没有实测通量时不要编造，第二页保留说明。
4. 把标准输出里的 HTML 路径交给用户。把标准错误里的警告、免责声明和各接口 error 写进回复。不要把 JSON 或整页 HTML 贴进对话。
5. 若报告命令输出 NEED_SETUP，说明安装时没配上。立刻回到上面的询问，配好后再出报告。

## 约束

不要手写另一套页面。不要把本技能复制到其他 agent 的 skills 目录。不要把 API Key 写进技能目录或回复。

## 带宽

脚本调用 tdde_predict_ivpt、tdde_translate_porcine_to_human、tdde_rank_candidates、tdde_optimize_structure。服务端不传分子 SVG，曲线和注意力权重仍会传来。本地补上分子图，再交给模板里的页面脚本画出四页。旧服务端若没带曲线或原子权重，报告仍会生成，对应的图会缺一块，标准错误会说明。

## 组件

缺 numpy、rdkit、httpx2 时自动用 pip 安装。默认源失败后改用清华镜像。不安装 Torch，不在本地跑预测模型。需要 Python 3.10 及以上。RDKit 与服务端同为 2023.9 或更新时，分子图与服务器一致。
