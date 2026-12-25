# Hakka-TshetUinh｜客家話《切韻》推導庫

將 [`Hakka-Char-Tables`](https://github.com/HakkaCL/Hakka-Char-Tables) 收錄的十個客家方言點（粵臺片梅惠小片 9 點 ＋ 閩西汀州片長汀 1 點）系統化形式為可執行的 `nk2028/tshet-uinh` 歷時音韻推導器，並自動產出《廣韻》畫像、全量實測記分板、嚴格一對一例外字庫與跨點音變總矩陣。

本庫與相關公開倉分工如下：

- **字表／詞表層**：[`Hakka-Char-Tables`](https://github.com/HakkaCL/Hakka-Char-Tables)（10 點字音表）／[`Hakka-Word-Tables`](https://github.com/HakkaCL/Hakka-Word-Tables)（9 點詞音表）
- **技能工具層**：[`Sinitic-Lexicon-Skills`](https://github.com/HakkaCL/Sinitic-Lexicon-Skills)（`dialect-tshet-uinh-deriver` 等無監督 EM 與評測腳本）
- **規律推導層（本庫）**：`Hakka-TshetUinh`（可執行 `tshet-uinh` 推導規則、實證精度與跨點比較總結；語法與 ESLint 規範完全相容 [`nk2028/tshet-uinh-examples`](https://github.com/nk2028/tshet-uinh-examples)，精選代表點可一鍵匯出向上游提 PR）

---

## 目前覆蓋與實測記分板

以下數字直接取自 [`synthesis/overview.md`](synthesis/overview.md)（對 `Hakka-Char-Tables` 繁體／通字條目實測）：

| 方言點 | Slug | 片區 | 推導狀態 | 上游對應 | EM對齊 / 字數 | Oracle Top-1 / 2 | 全字表 文 / 文∪白 (5折) | 例外字數 |
|---|---|---|---|---|---:|---:|---:|---:|
| 大埔百侯 | `dabu-baihou` | 粵臺·梅惠 | 已建規則 | `taibu` (PR待審) | 3,552 / 3,229 | 82.7% / 97.4% | 65.7% / **72.3%** (72.1%) | 614 |
| 香港新界 | `hongkong-newterritories` | 粵臺·梅惠 | 已建規則 | `hionggong` (PR待審) | 9,117 / 8,666 | 83.2% / 96.5% | 67.0% / **72.8%** (73.1%) | 1,591 |
| 興寧 | `xingning` | 粵臺·梅惠 | 已建規則 | `shinnien` (PR待審) | 6,245 / 5,355 | 77.1% / 93.8% | 68.2% / **73.3%** (74.2%) | 944 |
| 五華（華城） | `wuhua` | 粵臺·梅惠 | 已建規則 | `ngfa` (PR待審) | 4,154 / 3,636 | 78.2% / 94.8% | 67.3% / **73.7%** (74.2%) | 610 |
| 梅縣（梅城） | `meixian` | 粵臺·梅惠 | 已建規則 | `moiyen` (預留) | 2,554 / 2,156 | 76.1% / 93.4% | 60.5% / **70.0%** (71.4%) | 375 |
| 長汀 | `changting` | 汀州片 | 已建規則 | `chongtin` (預留) | 4,294 / 3,528 | 72.8% / 91.9% | 62.7% / **70.0%** (70.4%) | 602 |
| 深圳寶安 | `shenzhen-baoan` | 粵臺·梅惠 | 已建規則 | 自留對照 | 13,586 / 10,611 | 74.8% / 91.8% | 69.0% / **77.6%** (78.3%) | 1,363 |
| 惠陽（1987） | `huiyang-1987` | 粵臺·梅惠 | 已建規則 | 自留對照 | 1,204 / 1,184 | 93.4% / 99.8% | 74.0% / **85.1%** (85.7%) | 128 |
| 惠陽淡水 | `huiyang-danshui` | 粵臺·梅惠 | 已建規則 | 自留對照 | 750 / 703 | 91.7% / 98.9% | 76.1% / **81.6%** (84.0%) | 93 |
| 惠東大嶺 | `huidong-daling` | 粵臺·梅惠 | 已建規則 | 自留對照 | 689 / 652 | 91.9% / 99.1% | 61.3% / **74.5%** (77.7%) | 105 |

---

## 目錄結構

```text
Hakka-TshetUinh/
├── dialects.json          # 十點權威元數據註冊表（slug 與 Hakka-Char-Tables 一一對應）
├── schemas/               # 可執行 TshetUinh 推導器（嚴禁字頭硬編碼）
├── profiles/              # 10 點《廣韻》→ 方言語音畫像（profile_mc_rules.py 產出）
├── eval/                  # 各已建點評測 JSON（含 5 折驗證）與嚴格一對一例外字 TSV
├── synthesis/
│   ├── overview.md        # 10 點全景記分板、分攝精度、殘差與待建點預警
│   └── sound_laws.md      # 跨 10 點調類／聲母／韻攝中古→現代演變對照總矩陣
├── scripts/
│   ├── run_profiles.py    # 批量更新 profiles/*.md
│   ├── run_evals.mjs      # 批量評測已建推導器並產出 eval/*.{json,exceptions.tsv}
│   ├── synthesize.py      # 彙總生成 synthesis/overview.md 與 synthesis/sound_laws.md
│   └── export_upstream.mjs# 通過 lint 後匯出單檔至 nk2028/tshet-uinh-examples 命名格式
├── build/main.js          # 打包 dist/index.{js,d.ts}（匯出 slug ID 與上游別名）
└── test/main.js           # 全量 3,804 個音韻地位 0 報錯與各音標選項回歸測試
```

---

## 規則撰寫原則

1. **純音韻規則、禁止查字表**：每個推導器不存取 `字頭`，不內嵌單字例外清單；規則外之訓讀、借讀與待回核字音一律留在 `eval/<slug>.exceptions.tsv` 追蹤。
2. **兩階段解耦**：Stage 1（`聲母規則`／`韻母規則`／`聲調規則`）描述中古條件與文白層分叉；Stage 2（表面音系調整）統一收斂送氣／顎化／介音脫落／舌尖元音／成音節鼻音等音位制約。
3. **不重複複製母本數據**：評測與畫像直接讀取同級目錄 `../Hakka-Char-Tables/data/`（可藉環境變數 `HAKKA_CHAR_TABLES_DIR` 與 `SINITIC_LEXICON_SKILLS_DIR` 覆寫）。

---

## 快速指令

```bash
npm install
npm run lint         # 採 tshet-uinh-examples 同款規則（含 tagged-is）
npm run build        # 產出 dist/index.js 與 dist/index.d.ts
npm test             # 逐點遍歷全部 3,804 個音韻地位並校驗樣例與選項

# 依賴本地同級目錄 ../Hakka-Char-Tables 與 ../sinitic-lexicon-skills（已先執行 fetch_open_data.py）
npm run profile      # 更新全部 10 點（或 node/python 指定 --dialect changting）
npm run eval         # 重跑所有已建推導器的全量評測與 5 折留一驗證
npm run synthesize   # 重新產生 synthesis/overview.md 與 synthesis/sound_laws.md

# 匯出精選方言點準備提上游 PR
npm run export-upstream -- wuhua --out-dir ../tshet-uinh-examples
```

---

## 授權與歸屬

- 本倉庫程式碼、推導規則與分析報告採 [MITNC-1.1](LICENSE)（MIT + No Capture）授權；從 `nk2028/tshet-uinh-examples` 移植／改寫之規則與 ESLint 外掛保留原作者之原始 MIT 授權與版權聲明，詳見 [LICENSE](LICENSE) 與 [NOTICE.md](NOTICE.md)。
- 評測過程不複製原詞典釋義或書面版面；`Hakka-Char-Tables` 整理之字音對應資料本身歸屬 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/legalcode)。
