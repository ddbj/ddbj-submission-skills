# ddbj-submission-skills

DDBJ に塩基配列を登録するためのファイル（MSS 形式の `.ann` と FASTA）を、AI エージェント（Claude Code など）と一緒に作って確かめるためのスキル集です。公開されている情報とツールだけを使います。

[English](#english)

## スキル

| スキル | できること |
|---|---|
| `prepare-mss-inputs` | 登録の種類と手元のデータを聞いて使うツールを決め、入力ファイル（common JSON、sequence role ファイル、gff2mss の設定など）を一緒に作る |
| `gff-to-mss` | 遺伝子予測ツールの GFF/GTF を正準 GFF3 に整え、MSS の `.ann` と FASTA に変換する |
| `validate-mss` | `.ann` と FASTA を ddbj-validator で検証し、結果を読んで次にすることをまとめる |
| `mark-partial-ends` | 開始/終止コドンのない CDS の端と、CDS と同じ位置で終わる（UTR のない）mRNA の端を partial にする |
| `submission-cards` | DDBJ のキュレーターがまとめた「カード」（指摘ごとの確かめ方と直し方）を、validator の指摘やファイルの問題から引く |

## インストール（Claude Code）

```
/plugin marketplace add ddbj/ddbj-submission-skills
/plugin install ddbj-submission-skills@ddbj-submission-skills
/plugin install ddbj-submission-tools@ddbj-submission-skills    # ツールも入れる場合（下の「必要なツール」）
```

スキルは Agent Skills の形式なので、ほかのエージェントでも `plugins/ddbj-submission-skills/skills/` の各ディレクトリを読み込ませて使えます。

## 必要なツール

- [ddbj-submission-tools](https://github.com/ddbj/ddbj-submission-tools) 0.1.5 以上。次のどれかで入れます
  - **Claude Code のプラグイン**（おすすめ）：`/plugin install ddbj-submission-tools@ddbj-submission-skills`。セッションの開始時に、決まった版（今は v0.5.0）をプラグインのデータの場所に入れ、コマンド（`gff2mss`、`ann_fix`、`ddbj-auth` など）を使えるようにします。最初の 1 回は 30 秒ほどかかります。Python 3.11 以上と `bash` が必要です（Linux、macOS）。claude.ai や Cowork では動きません
  - pip：`pip install "git+https://github.com/ddbj/ddbj-submission-tools@v0.5.0"`（Python 3.11 以上）
  - コンテナ：`ghcr.io/ddbj/ddbj-submission-tools:0.5.0`
- [ddbj-validator](https://github.com/ddbj/ddbj-validator)（`validate-mss` で使う）
  - コンテナ：`ghcr.io/ddbj/ddbj-validator`、または pip（リポジトリの README を参照）

## カード

`plugins/ddbj-submission-skills/skills/submission-cards/cards/<id>.md` が 1 枚のカードです。先頭の YAML に、何で気づくか（`triggers`）、誰が決めるか（`decision`）、直し方（`fix`）を書き、本文に確かめ方と直し方を書きます。カードは DDBJ のキュレーターが査定の経験から書き、承認を経てここに加えます。

検査と索引の更新（PyYAML が必要）：

```bash
python3 scripts/cards.py check plugins/ddbj-submission-skills/skills/submission-cards --repo public
python3 scripts/cards.py index plugins/ddbj-submission-skills/skills/submission-cards
```

## 注意

- 作るファイルには、登録者ご自身の連絡先などが入ります。共有するときは気を付けてください
- 中身を消したり変えたりする修正は、必ず確認してから行います
- 登録の受付や査定は DDBJ が行います。このスキルで検証を通っても、登録が受理されることを保証するものではありません

## ライセンス

MIT

---

## English

Skills for preparing and checking DDBJ nucleotide sequence submission files (MSS `.ann` + FASTA) together with an AI agent such as Claude Code. They use public information and tools only.

### Skills

| Skill | What it does |
|---|---|
| `prepare-mss-inputs` | Asks what you are submitting and what data you have, picks the tool, and writes its input files with you (common JSON, sequence role file, gff2mss config, ...) |
| `gff-to-mss` | Turns a gene predictor's GFF/GTF into canonical GFF3 and converts it to MSS `.ann` + FASTA |
| `validate-mss` | Runs ddbj-validator on `.ann` + FASTA, reads the reports, and summarizes what to do next |
| `mark-partial-ends` | Marks CDS ends without a start/stop codon and mRNA ends at a CDS end (no UTR) as partial |
| `submission-cards` | Looks up "cards" written by DDBJ curators — how to check and fix a validator finding or a file problem |

### Install (Claude Code)

```
/plugin marketplace add ddbj/ddbj-submission-skills
/plugin install ddbj-submission-skills@ddbj-submission-skills
/plugin install ddbj-submission-tools@ddbj-submission-skills    # also the tools (see "Required tools")
```

The skills follow the Agent Skills format, so other agents can load the directories under `plugins/ddbj-submission-skills/skills/`.

### Required tools

- [ddbj-submission-tools](https://github.com/ddbj/ddbj-submission-tools) 0.1.5 or later, in one of these ways
  - **Claude Code plugin** (recommended): `/plugin install ddbj-submission-tools@ddbj-submission-skills`. At session start it installs a pinned version (now v0.5.0) into the plugin's data directory and puts its commands (`gff2mss`, `ann_fix`, `ddbj-auth`, ...) on PATH. The first time takes about 30 seconds. Needs Python 3.11+ and `bash` (Linux, macOS). Does not run in claude.ai or Cowork
  - pip: `pip install "git+https://github.com/ddbj/ddbj-submission-tools@v0.5.0"` (Python 3.11+)
  - container: `ghcr.io/ddbj/ddbj-submission-tools:0.5.0`
- [ddbj-validator](https://github.com/ddbj/ddbj-validator) (used by `validate-mss`)
  - container: `ghcr.io/ddbj/ddbj-validator`, or pip (see its README)

### Cards

Each `plugins/ddbj-submission-skills/skills/submission-cards/cards/<id>.md` is one card. Its YAML front matter says what triggers it (`triggers`), who decides (`decision`) and how to fix it (`fix`); the body explains how to check and fix. DDBJ curators write cards from their review experience, and they are added here after approval.

Check the cards and rebuild the index (needs PyYAML):

```bash
python3 scripts/cards.py check plugins/ddbj-submission-skills/skills/submission-cards --repo public
python3 scripts/cards.py index plugins/ddbj-submission-skills/skills/submission-cards
```

### Notes

- The files you create contain your own contact details; take care when sharing them
- Changes that delete or alter annotation are made only after you confirm them
- DDBJ receives and reviews submissions. Passing these checks does not guarantee acceptance

### License

MIT
