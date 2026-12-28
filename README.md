# Zhiyan Writer

A Chinese writing and editing toolkit for AI assistants. Use it to rewrite stiff dialogue, edit a voiceover, check what a report actually says or give a presentation slide a clearer title.

[中文使用说明](README.zh-CN.md) · [通用指令](Prompt.txt) · [完整写作指南](Zhiyan-Writer.txt) · [Skill ZIP](https://github.com/ZhiyankejiAI/zhiyan-writer/raw/refs/heads/main/chinese-writing-director.zip) · [MIT](LICENSE)

## Pick one way to start

| Your setup | What to do |
| --- | --- |
| A chat that accepts Chinese text | Copy [Prompt.txt](Prompt.txt) into the chat, add your draft and say who will read it. No installation needed. |
| A chat that can read text attachments | Download [Zhiyan-Writer.txt](https://github.com/ZhiyankejiAI/zhiyan-writer/raw/refs/heads/main/Zhiyan-Writer.txt). Attach it as a guide, then send the task and draft below. It includes the writing rules and examples. |
| An app that supports Agent Skills | Get [chinese-writing-director.zip](https://github.com/ZhiyankejiAI/zhiyan-writer/raw/refs/heads/main/chinese-writing-director.zip). Upload the ZIP if the app supports it, or extract the folder into its skills directory. |

The chat options work as instructions for the current conversation. They do not install a skill or run Python. How much of an attachment the assistant reads, how it follows instructions and whether it remembers them depend on the app and model. Remove private details before sharing a draft.

## Try it

After you paste the prompt or attach the guide, send this message.

```text
按 Zhiyan Writer 改一下这段读者群通知。保留日期和时间，只给成稿。

因本馆将于周三上午开展设备检修工作，届时将暂停对外开放，
并于当日下午两点恢复正常开放。
```

One possible edit

> 周三上午馆里要检修设备，暂停开放。下午两点照常开馆。

## Agent Skills

The [single-skill ZIP](https://github.com/ZhiyankejiAI/zhiyan-writer/raw/refs/heads/main/chinese-writing-director.zip) contains one folder with `chinese-writing-director/SKILL.md` and its support files. GitHub’s **Download ZIP** includes the entire repository, so use the single-skill ZIP for import. Check what your client supports before installing the folder.

- [Claude](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills) with custom skill uploads can import the single-skill ZIP.
- [Claude Code](https://code.claude.com/docs/en/skills) supports a personal folder at `~/.claude/skills/chinese-writing-director/`.
- [Gemini CLI](https://geminicli.com/docs/cli/skills/) and [GitHub Copilot clients that support personal skills](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills) can use `~/.agents/skills/chinese-writing-director/`. Multiple clients may read that shared location. Use a client-specific directory if you want to limit the installation.
- [Codex](https://developers.openai.com/codex/skills) users can keep an existing installation. For a new installation, ask Codex to install the [original skill folder](chinese-writing-director/SKILL.md) from this repository. Start a new chat and invoke it with `$chinese-writing-director`.

## Install from source and run checks

The [source archive](https://github.com/ZhiyankejiAI/zhiyan-writer/archive/refs/heads/main.zip) includes the original Codex installer, optional local checks and tests. The folder in the source tree keeps its existing Codex integration. The portable ZIP uses the same writing resources with a client-neutral entry point. Python 3.10+ is only needed for these local tools.

```sh
python -B -X utf8 tools/install.py install
python -B -X utf8 tools/install.py check
```

The installer defaults to `$CODEX_HOME/skills` or `~/.codex/skills`. Pass `--skills-dir` with a different parent directory to target another local client. Run `update` only for an unmodified copy previously installed by the script. Back up manual installs separately.

```sh
python -B -X utf8 build_portable.py --check
python -B -X utf8 -m unittest discover -s tests -q
python -B -X utf8 chinese-writing-director/scripts/run_eval.py check
```

After editing the source, run `python -B -X utf8 build_portable.py` to rebuild the guide and ZIP. The short prompt is curated separately. The optional [local checker](chinese-writing-director/scripts/check_output.py) flags changes worth reviewing. It cannot verify every fact or determine whether AI wrote a text.

[Browse 34 practice cases](chinese-writing-director/evals/test-cases.json) · [Report an issue with an anonymized example](https://github.com/ZhiyankejiAI/zhiyan-writer/issues)
