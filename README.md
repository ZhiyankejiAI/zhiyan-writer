# Zhiyan Writer

A Codex skill for editing Chinese copy, dialogue and scripts. It keeps the facts and the speaker’s voice intact while smoothing out stiff phrasing.

[中文使用说明](README.zh-CN.md) · [Download ZIP](https://github.com/ZhiyankejiAI/zhiyan-writer/archive/refs/heads/main.zip) · [Examples](chinese-writing-director/examples/bad-vs-good.md) · [MIT license](LICENSE)

## Install

Paste this into Codex.

```text
Install the chinese-writing-director skill from https://github.com/ZhiyankejiAI/zhiyan-writer.
If a copy already exists, keep it and ask before replacing it.
```

Start a new Codex chat. The skill appears as **Zhiyan Writer**. Use `$chinese-writing-director` to call it.

## Try it

Copy this prompt, then replace the example with your own draft.

```text
$chinese-writing-director Rewrite this announcement in everyday Chinese.
Keep the date and time. Return only the revised notice.

因本馆将于周三上午开展设备检修工作，届时将暂停对外开放，
并于当日下午两点恢复正常开放。
```

One possible edit

> 周三上午馆里要检修设备，暂停开放。下午两点照常开馆。

For dialogue, tell Codex who is speaking and what each person wants. For a light edit, ask it to flag awkward lines first. Remove personal or confidential details before sharing a draft.

## Manual installation

Unzip the download and run these commands in the repository root with Python 3.10 or later.

```sh
python -B -X utf8 tools/install.py install
python -B -X utf8 tools/install.py check
```

The installer uses `$CODEX_HOME/skills` or `~/.codex/skills` by default. To update an unmodified copy installed by this script, download a fresh ZIP and run `python -B -X utf8 tools/install.py update` from the new folder.

## Tests

```sh
python -B -X utf8 -m unittest discover -s tests -q
python -B -X utf8 chinese-writing-director/scripts/run_eval.py check
```

The [34 practice cases](chinese-writing-director/evals/test-cases.json) cover six types of writing. Use the [review rubric](chinese-writing-director/evals/scoring-rubric.md) to judge the results in context.

[Report an issue](https://github.com/ZhiyankejiAI/zhiyan-writer/issues) with a short, anonymized example.
