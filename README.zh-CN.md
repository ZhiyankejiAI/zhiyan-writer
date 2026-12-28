# Zhiyan Writer

[English](README.md) · [下载 ZIP](https://github.com/ZhiyankejiAI/zhiyan-writer/archive/refs/heads/main.zip) · [写作规则](chinese-writing-director/SKILL.md) · [MIT](LICENSE)

这是一款给 Codex 用的中文写作 Skill。文案读起来太硬、对白像背台词，或者一段口述不知道怎么落笔，都可以把原稿贴给它试试。

## 怎么安装

把下面这句话发给 Codex。

```text
请从 https://github.com/ZhiyankejiAI/zhiyan-writer 安装 chinese-writing-director 目录里的 Skill。已有同名版本的话，请先保留原版，替换前问我。
```

安装后新开一个会话。列表里显示的名字是 **Zhiyan Writer**，输入 `$chinese-writing-director` 就能调用。

## 第一次怎么用

复制下面这段试试。换成自己的原稿时，顺手说一句准备发给谁看、哪些信息不能改。

```text
$chinese-writing-director 这段通知要发到读者群。写得自然些，日期和时间别动，只给改好的版本。

因本馆将于周三上午开展设备检修工作，届时将暂停对外开放，
并于当日下午两点恢复正常开放。
```

比如可以改成这样。

> 周三上午馆里要检修设备，暂停开放。下午两点照常开馆。

如果只想看看哪里别扭，加一句“先指出问题，别改原文”。涉及客户或家人的内容，贴稿前记得隐去姓名和联系方式。

## 对白怎么改


有时候，一段对话每句话都说得通，连起来却像两个人在背台词。

父女俩爬山，爸爸走累了，嘴上还不肯承认。女儿想陪他歇一会儿。

| 原稿 | 试着这样写 |
| --- | --- |
| 女儿　爸，要不要歇会儿？<br>父亲　你累了？<br>女儿　嗯，腿有点酸。<br>父亲　平时就叫你多锻炼。<br>女儿　你喝不喝水？<br>父亲　给我来一口。 | 女儿在长椅上坐下，把包搁在旁边。<br><br>女儿　爸，我腿都酸了，咱歇会儿吧。<br>父亲　你看看你，这才爬了多远。平时让你多锻炼锻炼……<br><br>女儿低头翻包找水。<br><br>父亲　包往那头挪挪。<br><br>女儿把包抱到腿上。父亲挨着她坐下，接过水瓶，喝了小半瓶。 |

原稿里的“你喝不喝水”单独看没什么问题。放回这场戏里，“包往那头挪挪”已经让人听出爸爸也想歇一会儿了。

<details>
<summary>手动安装和更新</summary>

下载本仓库的 ZIP 并解压。将整个 `chinese-writing-director` 文件夹复制到个人技能目录 `~/.codex/skills/`，确认 `SKILL.md` 在 `~/.codex/skills/chinese-writing-director/` 下。设置过 `CODEX_HOME` 的用户请使用该目录下的 `skills`。遇到同名文件夹请先备份到技能目录外。

也可以在仓库根目录运行安装脚本。脚本使用 Python 3.10 或更高版本的标准库。

```shell
python -B -X utf8 tools/install.py install
python -B -X utf8 tools/install.py check
```

通过这个脚本安装后，获取新版源码，在新版仓库根目录运行以下命令。

```shell
python -B -X utf8 tools/install.py update
```

脚本只更新自己安装且内容未被改动的副本。旧版保存在与 `skills` 同级的 `.chinese-writing-director-backups` 中。手动安装的副本请按原方式更新。

</details>

## 拿一段自己的稿子试试

**文案润色**　平常你会怎么说，可以接在原稿后面。口述时漏掉的细节，改稿会回到原文里核对。

```text
$chinese-writing-director 帮我把下面这段话改得自然些。保留我平时说话的口气，
别添经历和对白，只给成稿。
```

**生活对白**　觉得哪两句特别别扭，就圈出那两句。需要保留的结尾也可以提前说。

```text
$chinese-writing-director 姐弟俩在雨里忙着搬货，这几句话听着却像站在旁边商量。
帮我把这几轮对白重新写一下。动作能演出来，最后一句原样保留。
```

**汇报和 PPT**　适合核对一句话有没有把计划写成结果，把人次写成人数。

```text
$chinese-writing-director 下面这句话要放在项目汇报里。给我一行标题和两句正文，
把去年的记录和今年的计划分开。
去年办了 8 场亲子共读，签到表合计 126 人次，今年计划办 12 场。
```

这段汇报可以这样写。

> **今年计划开展 12 场亲子共读活动**
>
> 去年共举办 8 场，累计签到 126 人次。今年计划比去年多办 4 场。

只想听意见，可以加一句“只检查，不改写”。口播、展览文案和文化策划也可以直接说明用途。

## 想看看它怎么改

| 场景 | 写作参考 | 示例 |
| --- | --- | --- |
| 日常表达、人物介绍 | [哪些话可以省](chinese-writing-director/references/sentence-naturalness.md) | [轻改和重写](chinese-writing-director/examples/bad-vs-good.md) |
| 短剧、小说 | [人物为什么要开口](chinese-writing-director/references/dialogue-writing.md) | [对白前后对照](chinese-writing-director/examples/dialogue-examples.md) |
| 商务方案、汇报 | [事实与判断](chinese-writing-director/references/business-writing.md) | [标题与导语](chinese-writing-director/examples/title-examples.md) |
| 展览、地方文化 | [从材料里找主题](chinese-writing-director/references/cultural-planning.md) | [留一角蓝](chinese-writing-director/examples/cultural-examples.md) |
| 视频口播 | [按听众的节奏写](chinese-writing-director/references/style-profiles.md) | [题库里的 F 组](chinese-writing-director/evals/test-cases.json) |

## 本地检查和测试

日常写稿只需加载 Skill。随附的 Python 脚本可以单独使用，不需要第三方依赖。在仓库根目录运行以下命令。

```shell
python -B -X utf8 -m unittest discover -s tests -q
python -B -X utf8 chinese-writing-director/scripts/run_eval.py check
```

[34 道练习题](chinese-writing-director/evals/test-cases.json)覆盖六类写作任务。示范稿附有编辑自评。上面的命令会检查文件、题库和脚本，文字是否合适仍要对照使用场景判断。详见[评审量表](chinese-writing-director/evals/scoring-rubric.md)和[复测方法](chinese-writing-director/evals/regression-tests.md)。

要检查自己的改稿，可准备两份 UTF-8 文本。

```shell
python -B -X utf8 chinese-writing-director/scripts/check_output.py 改稿.txt --original 原稿.txt --protect 青湾染坊 --genre business
```

脚本在本地比对数字、专名等可能的变化，只列待核对的地方，不给文字打“AI 率”。写作效果会随模型和材料变化，发布前请再核实人名、时间、数据和引语。

## 反馈

欢迎在 [Issues](https://github.com/ZhiyankejiAI/zhiyan-writer/issues) 里贴一小段脱敏后的例子。说说当时谁在跟谁讲话，哪句听着别扭，换成你会怎么说。请勿上传客户原稿、私人聊天或未公开的项目资料。

[MIT License](LICENSE)
