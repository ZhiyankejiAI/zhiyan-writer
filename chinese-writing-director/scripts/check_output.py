"""中文改稿风险提示。仅用标准库，读取 UTF-8 文本，不改文件。

python check_output.py 改稿.txt --original 原稿.txt --protect 折袖间 --genre dialogue

输出 JSON 数组。空数组只代表没有触发当前规则。原文以外的材料、人物关系、
合理的省略和计算依据仍需复核。数字以文本中的写法为准，不推断单位换算。
"""

from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys
import unicodedata


# 正则不尝试做分词。长单位在前，避免混淆“人次”和“人”、“万元”和“元”。
_UNITS = (
    r"个百分点|万亿元|万元|亿元|元|角|美元|公里/小时|公里|千米|毫米|厘米|平方米|千克|公斤|"
    r"小时|分钟|毫秒|秒|个月|年|月|日|天|周|人次|万人|人|家|笔|项|场|台|套|辆|"
    r"米|吨|拍|%|‰|[kK][mM]|[mM][sS]|[kK][gG]|GB|MB"
)
_NUMBER = re.compile(
    r"(?P<value>[+\-−]?(?:\d{1,2}:\d{2}(?::\d{2})?|\d{1,3}(?:,\d{3})+|\d+)"
    r"(?:\.\d+)?)(?:[ \t]*(?P<unit>" + _UNITS + r"))?"
)
_TERM = re.compile(r"[A-Za-z][A-Za-z0-9_]*(?:[.\-][A-Za-z0-9_]+)*")
_PARTY = re.compile(r"[甲乙丙丁]方|买方|卖方|出租方|承租方|委托方|受托方|采购人|投标人")
_NEG = re.compile(r"不得|(?<!可)不可|禁止|不准|不许|(?<!能)不能|无需|无须|未能|无法|不予|不再|"
                  r"不(?=接受|承担|提供|允许|计入|收费|保留|启用|收集|同意|退|报销|含)|"
                  r"未(?=经|获|提交|确认|通过|完成|批准|开放|上线|签署)|尚未|暂不|没(?:有)?(?=定|确认|完成|通过|批准)")
_NEG_PARTY = re.compile(r"(" + _PARTY.pattern + r")\s*(?:仍|也|均|都)?(?=" + _NEG.pattern + r")")
_QUALIFIED = re.compile(r"可能|预计|有望|拟(?=于|在|将|由|提交|建设|申请|启动|实施)|计划|力争|建议")
_ASSERTED = re.compile(r"已经|已(?=于|在|获|完成|通过|启动|实现|上线|确定|签署|批准)|必将|必然|肯定|保证|确保")
_OPTION = re.compile(r"允许|有权|可以|可自[行主]|可(?=在|于|由|向|申请|提交|撤回|扩|退|选|拒绝|继续|更换|查|领取)")
_DUTY = re.compile(r"必须|务必|须(?=由|在|于|经|向|按|先|提供|提交|申请|扩|退|接受)|应当")
_LIMIT = re.compile(r"至少|最多|至多|不得超过|不超过|不少于|不低于|不高于|大于|小于|低于|高于|超过")
_YEAR = re.compile(r"[〇零一二三四五六七八九]{4}(?=年)")
_CHINESE_DIGITS = str.maketrans("〇零一二三四五六七八九", "00123456789")
_DURATION = re.compile(r"(?<![第〇零一二两三四五六七八九十百千万])([一二两三四五六七八九]?十[一二三四五六七八九]?|[一二两三四五六七八九])(?=年|个月|周|天|小时|分钟|秒)")


def _small_amount(match):
    value = match[1].replace("两", "二").translate(_CHINESE_DIGITS)
    if "十" not in value:
        return value
    high, low = value.split("十")
    return (high or "1") + (low or "0")


def _quantities(text: str) -> list[str]:
    # 只在数字中移掉千位分隔符，保留原来的小数精度、符号和量纲。
    text = unicodedata.normalize("NFKC", text.replace("，", "、")).replace("−", "-")
    text = _YEAR.sub(lambda m: m[0].translate(_CHINESE_DIGITS), text)
    text = _DURATION.sub(_small_amount, text)
    return [m["value"].replace(",", "") + (m["unit"] or "") for m in _NUMBER.finditer(text)]


def _has_term(text: str, term: str) -> bool:
    if _TERM.fullmatch(term):
        return term in _TERM.findall(text)
    return term in text


def _compare(original: str, text: str, add) -> None:
    before, after = _quantities(original), _quantities(text)
    if before != after:
        old, new = Counter(before), Counter(after)
        if old == new:
            add("number_order", f"{before} → {after}",
                "数值出现的顺序变了。请对照对象、起止值和增减方向，确认是否只是调整了语序。")
        else:
            lost, extra = list((old - new).elements()), list((new - old).elements())
            add("quantity_change", f"原稿独有 {lost}，改稿独有 {extra}",
                "数值、单位或出现次数有变化。请核对换算、中文读法、推算依据和遗漏。")

    # 保留完整标识符，READY 不应在 NOT_READY 里命中。
    terms = set(_TERM.findall(original)) - set(_TERM.findall(text))
    missing = sorted(t for t in terms if len(t) > 1)
    if missing:
        add("term_change", "、".join(missing), "原稿中的英文名或标识符未按原样出现，请核对拼写、版本和大小写。")

    old_roles, new_roles = _PARTY.findall(original), _PARTY.findall(text)
    if old_roles and (set(old_roles) != set(new_roles) or
                      (Counter(old_roles) == Counter(new_roles) and old_roles != new_roles)):
        add("party_change", f"{old_roles} → {new_roles}",
            "当事人或前后次序有变化，请逐项对照谁有权、谁负责。")

    old_neg, new_neg = _NEG.findall(original), _NEG.findall(text)
    if len(old_neg) != len(new_neg):
        add("negation_change", f"{old_neg} → {new_neg}",
            "否定或限制用语的次数有变化，请核对是否把允许改成禁止、把尚未写成已经。")
    elif old_neg and set(old_roles) == set(new_roles):
        old_scope, new_scope = _NEG_PARTY.findall(original), _NEG_PARTY.findall(text)
        if old_scope and new_scope and Counter(old_scope) != Counter(new_scope):
            add("negation_change", f"{old_scope} → {new_scope}",
                "否定语前的当事人发生变化，核对限制条件适用于哪一方。")
    if _QUALIFIED.search(original) and not _QUALIFIED.search(text) and _ASSERTED.search(text):
        add("certainty_change", f"{_QUALIFIED.search(original)[0]} → {_ASSERTED.search(text)[0]}",
            "原稿有条件或预期，改稿出现明确断言。请核对承诺和进度是否有依据。")
    for first, second in ((_OPTION, _DUTY), (_DUTY, _OPTION)):
        if first.search(original) and second.search(text) and not second.search(original) and not first.search(text):
            add("modality_change", first.search(original)[0] + " → " + second.search(text)[0],
                "选择权与义务措辞可能互换。请核对约束针对谁，是否仍有选择余地。")
    if before and (_LIMIT.findall(original) != _LIMIT.findall(text)):
        add("limit_change", f"{_LIMIT.findall(original)} → {_LIMIT.findall(text)}",
            "请核对上限、下限和临界值是否包含在内。")


_TRANSLATION = re.compile(
    r"(?:通过|借助)[^。！？\n]{1,36}?[，,]?(?:使得|让[^，,。！？\n]{1,12}得以)|"
    r"(?:对于|针对)[^。！？\n]{1,22}?的[^。！？\n]{1,14}?的(?:确认|使用|管理|实施|处理|优化)|"
    r"获得(?:了)?(?:降低|减少|缩短|下降)|"
    r"将被(?:返回|进行|给予|执行)|"
    r"对[^，。！？\n]{1,16}?进行(?:一个|一次)?[^，。！？\n]{1,12}?的(?:操作|处理|开展)"
)
_FRAME = re.compile(r"(不是|不仅|并非)[^。！？\n]{1,42}?(?:而是|更是|还要|还能|而在|更要|更能)")
_SHORT = re.compile(r"[\u4e00-\u9fff]{1,3}(?:要|得|需)[\u4e00-\u9fff]{1,2}")
_PARALLEL = re.compile(r"^(?:持续|全面|大力|深入|进一步)?(推动|推进|提升|强化|深化|打造|构建|赋能|优化)")
_FORMAL_TITLE = re.compile(r"(?:先[^。！？\n]{2,24}[，,][^。！？\n]{0,8}再[^。！？\n]+。|[^。！？\n]*凭什么[^。！？\n]*？)$")
_CLAUSE = re.compile(r"[，,。！？!?；;、]+")


def _style(text: str, genre: str, add) -> None:
    for m in _TRANSLATION.finditer(text):
        add("translation", m[0], "介词、被动式或抽象动词可能使搭配生硬。试着找出动作和对象，再决定是否需要调序。")

    frames = Counter(m[1] for m in _FRAME.finditer(text))
    for frame, count in frames.items():
        if count >= 2:
            add("repeated_frame", f"{frame}…（{count} 处）", "转折或递进反复使用同一框架，检查每次对照是否都成立。")

    if genre == "title" and text.strip():
        title = text.strip().splitlines()[0]
        if _FORMAL_TITLE.fullmatch(title):
            add("title_role", title, "首行像操作说明或口头追问。正式汇报可把条件放入导语，行动页或设问页可以保留原句。")

    # 不跨行拼接不同的说话人。对话中单独一个“先做”常能从上一轮补出宾语。
    for raw in text.splitlines():
        line = raw.strip()
        if genre == "dialogue":
            line = re.sub(r"^[^：:。！？]{1,20}[：:]", "", line)
        clauses = [c.strip() for c in _CLAUSE.split(line) if c.strip()]
        run, clipped = [], []
        for clause in clauses:
            head = _PARALLEL.match(clause)
            if head and (not run or head[1] == _PARALLEL.match(run[-1])[1]):
                run.append(clause)
            else:
                run = [clause] if head else []
            if len(run) == 3:
                add("parallel", "，".join(run), "连续三项以同一类动作开头。核对各项是否有不同对象和实际内容。")

            if len(clause) <= 5 and not _quantities(clause):
                clipped.append(clause)
            else:
                clipped = []
            if len(clipped) >= 2 and all(_SHORT.fullmatch(s) for s in clipped[-2:]):
                add("compression", "，".join(clipped[-2:]), "连续短句只说了要求，请核对动作的对象和完成标准能否从上文找到。")
            elif len(clipped) == 3 and len(run) < 3 and (genre not in {"dialogue", "spoken", "voiceover"} or
                                        any(re.search(r"(要|先做|没走|得看|需要)$", s) for s in clipped)):
                add("compression", "，".join(clipped), "短句连排。若是报数、抢话或有明确前文，可保留，否则核对指代和衔接。")

        if genre in {"business", "formal", "general"} and len(clauses) == 1 and _SHORT.fullmatch(clauses[0]):
            if genre != "general" or clauses[0].endswith(("要看", "要做", "要办", "要管")):
                add("compression", line, "独立列出的要求较短。请确认读者能找到要做的事和责任人。")
        if genre in {"spoken", "voiceover"}:
            for sentence in re.split(r"[。！？!?]", line):
                if len(sentence) > 48 and len(_CLAUSE.findall(sentence)) >= 2:
                    add("spoken_length", sentence, "一句中包含多处停顿。试读时留意条件、动作和数字能否一次听清。")


def analyze(text: str, original: str | None = None, protect=(), genre: str = "general") -> list[dict]:
    """仅提出复核线索。protect 接受单个名称或名称序列，按原样检查。"""
    findings = []
    seen = set()

    def add(code: str, evidence: str, message: str):
        if (code, evidence) not in seen:
            seen.add((code, evidence))
            findings.append(dict(code=code, evidence=evidence, message=message))

    if not text.strip():
        add("empty", "", "未读到正文，请核对输入文件。")
    if isinstance(protect, str):
        protect = (protect,)
    for term in protect:
        if term.strip() and not _has_term(text, term):
            add("protected_missing", term, "指定保留的名称或原话未按原样出现，请核对。")
    if original is not None:
        _compare(original, text, add)
    _style(text, genre, add)
    return findings


def main() -> None:
    cli = argparse.ArgumentParser(description="只读检查中文改稿，输出 UTF-8 JSON 风险列表。发现风险仍正常退出。")
    cli.add_argument("text", type=Path, help="改稿文本文件（UTF-8）")
    cli.add_argument("--original", type=Path, help="原稿文本文件（UTF-8），用于比对数字、术语等")
    cli.add_argument("--protect", action="append", default=[], help="须逐字保留的名称或短语，可重复传入")
    cli.add_argument("--genre", default="general", help="dialogue 对白，business 正式方案，title 标题，spoken 口播，其他值用通用规则")
    args = cli.parse_args()
    try:
        text = args.text.read_text(encoding="utf-8-sig")
        source = args.original.read_text(encoding="utf-8-sig") if args.original else None
    except (OSError, UnicodeError) as exc:
        cli.error(f"无法读取 UTF-8 文本（{exc}）")
    output = analyze(text, source, args.protect, args.genre)
    sys.stdout.buffer.write((json.dumps(output, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


if __name__ == "__main__":
    main()
