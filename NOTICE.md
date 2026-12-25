# Notice & Attribution

## 1. Derived Work from `nk2028/tshet-uinh-examples`

The ESLint rule `rules/tagged-is.js`, ESLint style configuration in `eslint.config.js`, and portions of the following Hakka derivation schemas were ported or adapted from [nk2028/tshet-uinh-examples](https://github.com/nk2028/tshet-uinh-examples) under the MIT License:

- `schemas/dabu-baihou.js`: based on `taibu.js` (original author: 以成; subsequent IPA & rule refinements by huangjunxin)
- `schemas/hongkong-newterritories.js`: based on `hionggong.js` (original author: nk2028 contributors; Taiwan Hakka romanization option & rule refinements by huangjunxin)
- `schemas/xingning.js`: ported from `feat/shinnien` (`shinnien.js`, huangjunxin)
- `schemas/wuhua.js`: ported from `feat/ngfa` (`ngfa.js`, huangjunxin)

## 2. Empirical Character Tables & Tooling

- All empirical benchmarks, Middle Chinese profiles, and strict 1-to-1 exception logs evaluate against [Hakka-Char-Tables](https://github.com/HakkaCL/Hakka-Char-Tables) (CC BY 4.0) without copying dictionary text or definitions into this repository.
- Profiling and verification leverage [Sinitic-Lexicon-Skills](https://github.com/HakkaCL/Sinitic-Lexicon-Skills) (`dialect-tshet-uinh-deriver`, MITNC-1.1) together with open Guangyun data from `nk2028/tshet-uinh-data`.
