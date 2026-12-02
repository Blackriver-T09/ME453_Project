# ME 453 Fall 2026 — Project 工作区

**Group 1** ｜ Jiayang Chen (jc152) · Zhongrui Gong (zgong11) · Gongzan Wei (gongzan2)
Part 6 需评审：Group 6 / Group 9 / Group 11

| 关键日期（CT） | 事项 |
|---|---|
| **12/07 12:30**（北京 12/08 02:30） | Part 2–5 + 视频提交 |
| 12/14 23:59 | Part 6 同行评审 |

---

## 〇、在线仓库

<https://github.com/Blackriver-T09/ME453_Project>（`main` 分支）

- 只发布 **文档 / 代码 / 交付物**（32 个文件，约 9 MB）；`data/`（361 MB 原始数据）与
  `build/`（可重建的中间产物）不入库。
- 更新方式：`bash code/publish.sh`（已存在的分支会先 clone 再增量提交，可反复执行）。
- 克隆后要跑分析：把课程给的 `Part3.zip` 解压到 `data/part3/`，UCI 数据放到 `data/part4/`，
  安装 Poppler（`pdfimages`）后运行 `bash code/build_all.sh`。

---

## 一、先看哪个？（推荐顺序）

| 顺序 | 文档 | 用途 |
|---|---|---|
| 1 | [docs/00_项目详解.md](docs/00_项目详解.md) | **从零讲清这个 project 到底在干什么**（工艺→特征→统计→机器学习） |
| 2 | [docs/01_任务书中文翻译.md](docs/01_任务书中文翻译.md) | 任务书全文中文翻译（评分点、交付要求） |
| 3 | [submission/group1.pdf](submission/group1.pdf) | 最终报告（英文） |
| 4 | [docs/06_答辩问答.md](docs/06_答辩问答.md) | 19 个可能被问的问题 + 带数字的答案 |
| 5 | [docs/05_视频讲稿.md](docs/05_视频讲稿.md) | 6 分钟视频逐页讲稿 + 3 人分工 |
| 6 | [docs/07_完成情况报告.md](docs/07_完成情况报告.md) | 完成度自查 + 数据集位置 + 提交 checklist |

---

## 二、目录结构

```
Projects/
├── README.md                  ← 你在这里
├── group_info.json            组号/成员/评审组（finalize.py 的输入）
│
├── docs/                      说明与文档（全部中文）
│   ├── 00_项目详解.md           ⭐ 从零讲解
│   ├── 01_任务书中文翻译.md
│   ├── 02_Part2_文献综述.md     英文正文 + 中文对照 + 3 篇文献
│   ├── 03_Part1_组员邮件.md     邮件留档（已发送，TA 已分配 Group 1）
│   ├── 04_Part6_同行评审.md      评分模板与打分锚点
│   ├── 05_视频讲稿.md           6 分钟 Part 4 讲稿与分工
│   ├── 06_答辩问答.md           答辩 QA 速查
│   ├── 07_完成情况报告.md       完成度/数据位置/提交 checklist
│   └── Project - ME 453 - Fall 2026.pdf   原始任务书
│
├── submission/                ⭐ 交上去的东西都在这里
│   ├── group1.pdf             书面报告（全英文）
│   ├── group1.ipynb           源码（Part 3 + Part 4，已执行，全英文）
│   ├── group1_slides.pptx     视频用 11 页幻灯（全英文）
│   ├── part3b.csv             12 特征表（69×14）
│   └── group1_package.zip     以上四件打包
│
├── notebooks/                 工作版 notebook（改完重新生成 submission 用）
│   ├── part3_work.ipynb
│   ├── part4_work.ipynb
│   └── full_work.ipynb        合并版，提交就是它的副本
│
├── code/                      一键复现的全部脚本
│   ├── build_all.sh           ⭐ 一条命令从原始数据重建所有产物
│   ├── render_deck.py         用本机 PowerPoint 把 pptx 渲染成 PNG，自查排版
│   ├── part3_lib.py           切段 / 特征 / Fisher / 监测限
│   ├── run_part3.py           跑 Part 3 并出图出表
│   ├── make_notebook_p3.py    生成 Part 3 notebook
│   ├── make_notebook_p4.py    生成 Part 4 notebook
│   ├── merge_notebooks.py     合并成 full_work.ipynb
│   ├── make_slides.py         生成 11 页 Part 4 幻灯
│   ├── make_report.py         生成报告 markdown + PDF
│   └── finalize.py            填组号姓名 → 出 submission 包
│
├── data/                      原始数据（不进 git，361 MB）
│   ├── part3/                 Power_Signals/ Force_Signals/ WeldClassification.xls
│   ├── part4/                 Faults.NNA Faults27x7_var
│   └── part3.zip              课程原始压缩包
│
└── build/                     中间产物（可随时重建）
    ├── figs/                  所有图
    ├── out/                   中间 csv（fisher / monitoring / …）
    ├── report/                group_TBD_report.md / .pdf（未填名的版本）
    └── video/                 幻灯源文件
```

---

## 三、要做的事 & 状态

| 部分 | 分值 | 状态 |
|---|---|---|
| Part 1 组员邮件 | 5 | ✅ 已发送，TA 回信 Group 1（3 人已确认） |
| Part 2 工艺文献综述 | 5 | ✅ 草稿见 docs/02（**措辞要自己再改一遍**） |
| Part 3a 切段 | 5 | ✅ |
| Part 3b 12 个特征 + part3b.csv | 8 | ✅ |
| Part 3c Fisher 选特征 + 3D 图 | 5 | ✅ |
| Part 3d 直方图 / 监测限 / 漏检率 | 10 | ✅ |
| Part 3e 传感器对比 | 2 | ✅ |
| Part 4a/4b/4c 机器学习 | 35 | ✅ |
| Part 5 贡献声明 | 5 | ✅ 已按 3 人填（可按实际分工改） |
| 报告 PDF + ipynb | — | ✅ submission/ |
| **视频 6 分钟** | **15** | ⏳ 讲稿与幻灯现成，待三人录制 |
| Part 6 评审 Group 6/9/11 | 5 | ⏳ 待看视频后按 docs/04 打分 |

---

## 三之二、两条硬规矩

1. **交付物（submission/ 里的四件）必须全英文**：报告 PDF、ipynb（含 markdown 与代码注释）、
   part3b.csv、幻灯。已用脚本逐字检查过 CJK 字符数为 0。其余文档（docs/）仍是中文，方便阅读。
2. **Part 4 视频**：依次放映 11 页。Jiayang 负责第 1–3、10–11 页，Zhongrui 负责第 4–6 页，Gongzan 负责第 7–9 页。
   详见 [视频讲稿](docs/05_视频讲稿.md)。

## 四、核心结论（背这些数字就够答辩）

- **切段**：功率 = 功率 > 5% 峰值的最大区间；力 = 高通包络（阈值 0.15）的**最后一个振动段**，
  段长 0.291–0.307 s ≡ 设定的 0.3 s。
- **特征**：12 个，A 组焊机记录 4 个 / B 组功率时域 4 个 / C 组力信号频域 4 个。
- **选择**：Fisher 比 `F1+F2` 最大 → `a1` 10.30 > `power_peak` 8.59 > `power_std` 7.84。
- **监测限**：Good 类 ±3σ；漏检 35.1%（`power_peak`）/ 43.2%（`a1`）/ 62.2%（`power_std`），样本内误报 0/32，逐一留出良品时 `power_peak` 和 `power_std` 各误报 Run 65（1/32）。
- **组合监测**：样本内，Hotelling T² 漏检 14/37（37.8%），三条单变量限任一越界报警漏检 11/37（29.7%），
  峰值功率单独使用漏检 13/37（35.1%）。实际表现需在独立样本上按相同误报水平比较。
- **传感器**：在本批样本中，峰值功率的单特征漏检率最低，力信号主谱峰幅值 `a1` 的 Fisher 比之和最高。
- **Part 4**：UCI 钢板缺陷 1941×27、7 类；分层 7:3（1358/583）；ANOVA F + |r|≥0.9 剪枝 27→21；
  **SVM 77.2% / 宏 F1 0.802** > KNN 73.6% > CART 70.2%；差距 3.6 pp，精确 McNemar p = 0.028（显著）。

---

## 五、怎么改 / 怎么重跑

```bash
cd Projects
bash code/build_all.sh            # 全量重建（约 1min40s）：图 → notebook → 幻灯 → 报告 → 提交包
```

只想更新提交里的姓名/分工：

```bash
# 1. 改 group_info.json（group / peer_groups / members）
python code/finalize.py           # 只重出 submission/，不重跑分析
```

只想改文字（报告正文、讲稿）：

```bash
# 改 code/make_report.py 里的英文正文，然后：
python code/make_report.py        # 重出 build/report 下的 md + pdf
python code/finalize.py           # 填名并重新打包
```

---

## 六、两个已知的数据坑（报告 Appendix B 已写）

1. 实际是 **69 次**实验（10 psi 档只有 9 次），不是任务书说的 7×10=70。
2. **run 29 与 run 30 的功率/力文件字节完全相同**，但标签一个是 Good 一个是 Cold —— 必然给分类引入噪声。
