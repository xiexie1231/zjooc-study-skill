"""Play a verified, contiguous range of ZJOOC videos and check credited time."""
import argparse
import re
import sys
import time
from functools import partial
from browser_control import run, session_args

ROWS = """Array.from(document.querySelectorAll('tbody tr'),
    r => Array.from(r.cells, c => c.innerText.trim()).slice(-3))"""
STATE = """(() => {
    if (/请先登录|安全验证|请输入验证码|请完成验证/.test(document.body.innerText))
        return 'gate';
    const videos = document.querySelectorAll('video');
    if (videos.length !== 1) return null;
    const v = videos[0];
    return [v.currentSrc, v.currentTime, v.duration, v.paused, v.ended];
})()"""


def log(*values):
    print(time.strftime("%Y-%m-%d %H:%M:%S"), *values, flush=True)


def seconds(value):
    if not re.fullmatch(r"\d+:[0-5]\d:[0-5]\d", value):
        raise ValueError("成绩表时长格式不符")
    h, m, s = map(int, value.split(":"))
    return h * 3600 + m * 60 + s


def catalog(call, base):
    call("open", base + "plan")
    for _ in range(12):
        snap = call("snapshot", "-i")["snapshot"]
        entries = re.findall(r'treeitem "([^"\n]+)" \[level=3,[^\n]*?ref=(e\d+)', snap)
        if entries:
            return entries
        time.sleep(1)
    raise RuntimeError("未找到三级目录，请检查课程、登录状态和章节展开情况")


def read_page(call, base, page):
    call("open", base + "achievement")
    for _ in range(12):
        rows = call("eval", ROWS)["result"]
        if rows and all(len(row) == 3 for row in rows):
            break
        time.sleep(1)
    else:
        raise RuntimeError("成绩表未加载")
    for number in range(2, page + 1):
        snap = call("snapshot", "-i")["snapshot"]
        refs = re.findall(rf'listitem "{number}" \[[^\n]*?ref=(e\d+)', snap)
        if len(refs) != 1:
            raise RuntimeError("无法唯一定位成绩分页")
        call("click", "@" + refs[0])
        for _ in range(12):
            updated = call("eval", ROWS)["result"]
            if updated and updated != rows and all(len(row) == 3 for row in updated):
                rows = updated
                break
            time.sleep(1)
        else:
            raise RuntimeError("成绩分页未更新")
    return rows


def credit(call, args, base, page, title):
    call("tab", args.records)
    rows = read_page(call, base, page)
    matches = [row for row in rows if row[0] == title]
    if len(matches) != 1:
        raise RuntimeError("成绩页标题缺失或重复")
    _, watched, total = matches[0]
    log("平台记录", watched, "/", total)
    duration = seconds(total)
    if not duration or seconds(watched) > duration:
        raise ValueError("成绩表时长异常")
    call("tab", args.player)
    return seconds(watched), duration


def state(call):
    data = call("eval", STATE)["result"]
    if data == "gate":
        raise RuntimeError("请人工处理登录或验证")
    return data


def monitor(call, record, baseline, duration):
    for _ in range(15):
        video = state(call)
        if video and video[0] and video[2]:
            break
        time.sleep(2)
    else:
        raise RuntimeError("播放器未就绪")
    source, _, length, paused, ended = video
    if abs(length - duration) > 2:
        raise RuntimeError("播放器与平台总时长不一致")
    if paused and not ended:
        call("click", "canvas[class*=pausecenter]")
        time.sleep(3)
    last = -1
    next_check = time.monotonic() + 180
    while True:
        video = state(call)
        if not video:
            raise RuntimeError("播放器缺失或不唯一")
        current, pos, size, paused, ended = video
        log("播放器秒数", round(pos), "/", round(size))
        if current != source or size != length or ended or pos < last:
            # Auto-advance can replace the video before ended is observed.
            for delay in (6, 45):
                time.sleep(delay)
                watched, total = record()
                if watched == total == duration:
                    return
            raise RuntimeError("结束或换节后原视频未记满")
        if paused or pos == last:
            raise RuntimeError("播放暂停或停滞，请核查页面")
        if time.monotonic() >= next_check and length - pos > 40:
            watched, total = record()
            if total != duration or watched < baseline:
                raise RuntimeError("平台时长异常")
            if watched == baseline and pos >= baseline + 180:
                raise RuntimeError("播放器前进但平台记录未更新")
            baseline = watched
            next_check = time.monotonic() + 180
        last = pos
        time.sleep(min(60, max(3, length - pos + 1)))


def study(call, args, base):
    if args.player == args.records or not 1 <= args.first <= args.last:
        raise ValueError("需要两个不同标签和有效的起止序号")
    call("tab", args.player)
    labels = [name for name, _ in catalog(call, base)]
    if args.last > len(labels):
        raise ValueError("结束序号超出目录")
    call("tab", args.records)
    table = []
    page = 0
    while len(table) < len(labels):
        page += 1
        table.extend((row[0], page) for row in read_page(call, base, page))
    if len(table) != len(labels) or len(set(t for t, _ in table)) != len(labels):
        raise RuntimeError("目录和成绩表数量不一致或存在同名视频")
    for label, (title, _) in zip(labels, table):
        if not title or not re.search(r"(?:^|\s)" + re.escape(title) + r"(?:\s|$)", label):
            raise RuntimeError("目录与成绩表顺序或标题不一致")
    for index in range(args.first - 1, args.last):
        title, page = table[index]
        log("核对第", index + 1, "节")
        record = partial(credit, call, args, base, page, title)
        watched, duration = record()
        if watched == duration:
            log("已记满，跳过")
            continue
        entries = catalog(call, base)
        if [name for name, _ in entries] != labels:
            raise RuntimeError("目录已变化")
        call("click", "@" + entries[index][1])
        monitor(call, record, watched, duration)
        log("已核实记满", index + 1)
    log("指定范围已核完", args.first, args.last)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    session_args(parser)
    parser.add_argument("--course", required=True, help="ZJOOC course plan URL")
    parser.add_argument("--player", required=True, help="Dedicated playback tab ID")
    parser.add_argument("--records", required=True, help="Dedicated achievement tab ID")
    parser.add_argument("--first", required=True, type=int)
    parser.add_argument("--last", required=True, type=int)
    args = parser.parse_args()
    match = re.fullmatch(r"(https://www\.zjooc\.cn/ucenter/student/course/study/[\w-]+/)plan/?", args.course)
    if not match:
        parser.error("请提供在浙学课程目录的完整 HTTPS 地址，去掉查询参数")
    study(partial(run, args), args, match[1])
