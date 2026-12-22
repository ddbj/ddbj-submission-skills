# ddbj-submission-skills

DDBJ に塩基配列を登録するためのファイル（MSS 形式の `.ann` と FASTA）を、AI エージェント（Claude Code など）と一緒に作って確かめるためのスキル集です。公開されている情報とツールだけを使います。

[English](#english)

## スキル

| スキル | できること |
|---|---|
| `prepare-mss-inputs` | 登録の種類と手元のデータを聞いて使うツールを決め、入力ファイル（common JSON、sequence role ファイル、gff2mss の設定など）を一緒に作る |
| `gff-to-mss` | 遺伝子予測ツールの GFF/GTF を正準 GFF3 に整え、MSS の `.ann` と FASTA に変換する |
| `gff-rename-ids` | 複数のツールの GFF3 をまとめ、ID を `chr1_gene12-mRNA2-exon3` の形に付け直す（新旧 ID の対応表つき） |
| `gff-check-accessions` | GFF3 の ID・Name・Dbxref に他のデータベース（RefSeq、Ensembl など）のアクセッションがないか調べる |
| `validate-mss` | `.ann` と FASTA を ddbj-validator で検証し、結果を読んで次にすることをまとめる |
| `mark-partial-ends` | 開始/終止コドンのない CDS の端と、CDS と同じ位置で終わる（UTR のない）mRNA の端を partial にする |
| `submission-cards` | DDBJ のキュレーターがまとめた「カード」（指摘ごとの確かめ方と直し方）を、validator の指摘やファイルの問題から引く |

## 使う流れ

[ddbj-validator](https://github.com/ddbj/ddbj-validator)（DDBJ が登録ファイルの検証に使っているツール）で検証し、指摘を直すことが前提です。

1. 登録ファイルを作る（`prepare-mss-inputs`、`gff-to-mss`）
2. ddbj-validator で検証する（`validate-mss`）
3. 指摘を直す。直し方はカードを引き（`submission-cards`）、機械的に直せるものは ddbj-submission-tools の `ann_fix` や修正スクリプト（`mark-partial-ends` など）で直す。登録者が決めることは、エージェントが確認を求める
4. ERROR がなくなるまで 2〜3 を繰り返す。WARNING は意味を確かめ、直すか、そのままでよい理由をはっきりさせる

ddbj-validator は別に入れる必要があります（下の「必要なツール」）。

## インストール（Claude Code）

```
/plugin marketplace add ddbj/ddbj-submission-skills
/plugin install ddbj-submission-skills@ddbj-submission-skills
/plugin install ddbj-submission-tools@ddbj-submission-skills    # ツールも入れる場合（下の「必要なツール」）
```

### clone して入れる

リポジトリを clone しておけば、手元のディレクトリからも入れられます。

```bash
git clone https://github.com/ddbj/ddbj-submission-skills.git
```

- **Claude Code のプラグインとして**：marketplace に手元のパスを指定します。更新は `git pull` のあと `/plugin marketplace update ddbj-submission-skills`。

  ```
  /plugin marketplace add ./ddbj-submission-skills
  /plugin install ddbj-submission-skills@ddbj-submission-skills
  /plugin install ddbj-submission-tools@ddbj-submission-skills
  ```

- **Claude Code のスキルとして直接**：各スキルを `~/.claude/skills/`（そのプロジェクトだけなら `.claude/skills/`）にリンクします。同じ名前のスキルがすでにあれば `ln` が止まるので、確かめてから置き換えてください。更新は `git pull` だけです。ツールは下の「必要なツール」の pip かコンテナで入れます。

  ```bash
  mkdir -p ~/.claude/skills
  for d in "$PWD"/ddbj-submission-skills/plugins/ddbj-submission-skills/skills/*/; do
    ln -s "${d%/}" ~/.claude/skills/
  done
  ```

- **ほかのエージェント（Codex など）**：スキルは Agent Skills の形式です。エージェントに「`ddbj-submission-skills/plugins/ddbj-submission-skills/skills/` から作業に合うスキルの `SKILL.md` を読み、その手順に従って」と指示します。毎回指示しないで済むように、同じ文を作業ディレクトリの `AGENTS.md` に書いておくこともできます。ツールは pip かコンテナで入れます。

## 必要なツール

- [ddbj-submission-tools](https://github.com/ddbj/ddbj-submission-tools) 0.1.5 以上。次のどれかで入れます
  - **Claude Code のプラグイン**（おすすめ）：`/plugin install ddbj-submission-tools@ddbj-submission-skills`。セッションの開始時に、決まった版（今は v0.8.0）をプラグインのデータの場所に入れ、コマンド（`gff2mss`、`ann_fix` など）を使えるようにします。最初の 1 回は 30 秒ほどかかります。Python 3.11 以上と `bash` が必要です（Linux、macOS）。claude.ai や Cowork では動きません
  - pip：`pip install "git+https://github.com/ddbj/ddbj-submission-tools@v0.10.0"`（Python 3.11 以上）
  - コンテナ：`ghcr.io/ddbj/ddbj-submission-tools:<version>`
- [ddbj-validator](https://github.com/ddbj/ddbj-validator)（必須。`validate-mss` で使う）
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
| `gff-rename-ids` | Merges GFF3 files from several tools and renames IDs to `chr1_gene12-mRNA2-exon3` (with an old -> new ID table) |
| `gff-check-accessions` | Finds other databases' accessions (RefSeq, Ensembl, ...) in GFF3 ID, Name and Dbxref |
| `validate-mss` | Runs ddbj-validator on `.ann` + FASTA, reads the reports, and summarizes what to do next |
| `mark-partial-ends` | Marks CDS ends without a start/stop codon and mRNA ends at a CDS end (no UTR) as partial |
| `submission-cards` | Looks up "cards" written by DDBJ curators — how to check and fix a validator finding or a file problem |

### How it is used

The skills assume that the files are checked with [ddbj-validator](https://github.com/ddbj/ddbj-validator) (the tool DDBJ uses to validate submission files) and that its findings are fixed.

1. Make the submission files (`prepare-mss-inputs`, `gff-to-mss`)
2. Validate them with ddbj-validator (`validate-mss`)
3. Fix the findings: look up the card (`submission-cards`); fix mechanical ones with `ann_fix` or the fix scripts of ddbj-submission-tools (e.g. `mark-partial-ends`). The agent asks before anything the submitter has to decide
4. Repeat 2-3 until no ERROR remains. For each WARNING, check what it means and either fix it or be clear why it can stay

ddbj-validator has to be installed separately ("Required tools").

### Install (Claude Code)

```
/plugin marketplace add ddbj/ddbj-submission-skills
/plugin install ddbj-submission-skills@ddbj-submission-skills
/plugin install ddbj-submission-tools@ddbj-submission-skills    # also the tools (see "Required tools")
```

#### Install from a clone

With the repository cloned, you can install from the local directory.

```bash
git clone https://github.com/ddbj/ddbj-submission-skills.git
```

- **As a Claude Code plugin**: give the local path to the marketplace. To update, `git pull`, then `/plugin marketplace update ddbj-submission-skills`.

  ```
  /plugin marketplace add ./ddbj-submission-skills
  /plugin install ddbj-submission-skills@ddbj-submission-skills
  /plugin install ddbj-submission-tools@ddbj-submission-skills
  ```

- **As Claude Code skills directly**: link each skill into `~/.claude/skills/` (or `.claude/skills/` for one project). `ln` stops if a skill of the same name exists; check it before replacing. To update, `git pull`. Install the tools with pip or the container ("Required tools").

  ```bash
  mkdir -p ~/.claude/skills
  for d in "$PWD"/ddbj-submission-skills/plugins/ddbj-submission-skills/skills/*/; do
    ln -s "${d%/}" ~/.claude/skills/
  done
  ```

- **Other agents (Codex and others)**: the skills follow the Agent Skills format. Tell the agent: "Read the `SKILL.md` of the skill that fits the task under `ddbj-submission-skills/plugins/ddbj-submission-skills/skills/` and follow it." You can put the same sentence in `AGENTS.md` of your working directory. Install the tools with pip or the container.

### Required tools

- [ddbj-submission-tools](https://github.com/ddbj/ddbj-submission-tools) 0.1.5 or later, in one of these ways
  - **Claude Code plugin** (recommended): `/plugin install ddbj-submission-tools@ddbj-submission-skills`. At session start it installs a pinned version (now v0.8.0) into the plugin's data directory and puts its commands (`gff2mss`, `ann_fix`, ...) on PATH. The first time takes about 30 seconds. Needs Python 3.11+ and `bash` (Linux, macOS). Does not run in claude.ai or Cowork
  - pip: `pip install "git+https://github.com/ddbj/ddbj-submission-tools@v0.10.0"` (Python 3.11+)
  - container: `ghcr.io/ddbj/ddbj-submission-tools:<version>`
- [ddbj-validator](https://github.com/ddbj/ddbj-validator) (required; used by `validate-mss`)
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
