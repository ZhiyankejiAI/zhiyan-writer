# 如何复测

在技能目录使用 Python 3.10 或更高版本，不依赖第三方包。用 -B 避免在安装副本中生成缓存，结果放到安装目录之外。所有输出路径应为新文件或新目录。若从完整项目根目录运行，给脚本加前缀 chinese-writing-director/。

1. `python -B scripts/run_eval.py check` 核对[题库](test-cases.json)并扫描示范稿。题号、字段、每类最低题量和分值范围必须有效。风险数只供复查。
2. `python -B scripts/run_eval.py export ../external.json` 生成逐题补测模板，另存一份后填写原样答复和元数据。通过 `python -B scripts/run_eval.py verify ../external-filled.json` 核对。没有回收的卷子保留空白。
3. 有四组实答时，`python -B scripts/run_eval.py blind ../r1 ../anonymous`。每个实验臂和题类对应一个 A-B 形式的目录，内含 request.json 的 arm、category、model 与 prompt（第一行说明，随后是仅含 id、context、task、original 的 JSON 数组），outputs.json 是按题号索引的原答字符串。可附加 --external 替换 D 臂，单题和批量设置的差异须另记。只将 anonymous/review 中的文件和量表交给评审。
4. 每份评审文件是数组，每项如 `{"token":"A01-1","scores":[22,14,13,15,null,9,10],"critical":false,"reason":"前问已明确对象，短答成立。","reviewer":"填写评审来源"}`。按[量表](scoring-rubric.md)判断。每个匿名号只给一项。第二位评审单独汇总，不能直接混入第一批。
5. `python -B scripts/run_eval.py score ../anonymous ../reviews.json --out ../scores.json`。可连续列出多份覆盖不同题目的文件。少一题、重复、第五项不适用却有分、盲卷被改都应停止。

## 每次变更后的检查

- A 组把同一句放回两处。要能同时放过自然省略和补回关键对象。B 组对照各人所知、现场距离、换声和转折。
- C 组复算数字，检查拟办和已办。D 组分别读主副题、导语和正文，再看带判断和动作的题有没有被一律名词化。
- E 组逐项指出地方材料、当代解读与提案动作的区别。F 组让听众不看屏幕复述流程，不把默读当作真人录音。
- 复测优先拿失败题和相近反例验证修订，另存结果并标出题号。只有另跑全卷才能更新整批通过率。示范稿用于对照，实际评审时不随题面发送。
