"""活动爬塔场景处理。

点击方式见 ``png/hdpt``：

- suoding / tiaozhan / jixu：点击图片坐标
- rukou / pzhj / pzhj2 / bx / dy：点击图片坐标
- jiangli / jiangli2：点击通用坐标
- buji：点击固定坐标 (1095, 138)
- xyc：点击固定坐标 (746, 438)
- syc：点击固定坐标 (521, 480)

分支优先级：jujue > cgw > suoding > rukou/pzhj/pzhj2/bx/dy > tiaozhan > jixu >
jiangli/jiangli2 > buji > xyc > syc。
suoding 与 tiaozhan 同时出现时只点 suoding。

挑战计数复用通用的 :func:`count_challenge`：连续点击 tiaozhan 4 次未识别到其它
画面视为异常并停止运行。jujue / cgw 为通用模板，保持识别处理。
识别到 exit 视为任务完成，直接停止运行。
"""

from __future__ import annotations

from scenes.scene_api import SceneResult
from scenes.scene_common import COUNT_OK, click_center, click_xy, count_challenge, log_results

# buji / xyc / syc 固定点击坐标
BUJI_CLICK_X = 1095
BUJI_CLICK_Y = 138
XYC_CLICK_X = 746
XYC_CLICK_Y = 438
SYC_CLICK_X = 521
SYC_CLICK_Y = 480

# 点击图片中心的图片（pzhj 同时匹配 pzhj2）
IMAGE_NAMES = ('rukou', 'pzhj', 'bx', 'dy')


def handle_scene(ctx):
    """处理一轮识别结果：suoding 优先，挑战则计入次数。"""
    state = ctx.state
    recognizer = ctx.recognizer
    results = ctx.results
    stop = False

    log_results(results, ctx.log)

    # 识别到 exit 视为任务完成，直接停止运行
    if any('exit' in r['name'].lower() for r in results):
        ctx.log("识别到exit，任务完成，停止运行")
        recognizer.stop_reason = "image"
        recognizer.stop()
        return SceneResult(stop=True)

    # 预检测：suoding 与 tiaozhan 同时出现时，只点 suoding
    has_suoding = any('suoding' in r['name'].lower() for r in results)

    for r in results:
        name_lower = r['name'].lower()

        # 通用拒绝模板，优先级最高
        if 'jujue' in name_lower:
            click_xy(recognizer, 870, 583)
            state.consecutive_challenge = 0
            state.last_clicked_tiaozhan = False
            continue

        # 超鬼王门票掉落确认，通用模板
        if 'cgw' in name_lower:
            click_center(recognizer, r)
            state.consecutive_challenge = 0
            continue

        # suoding 优先级第一
        if 'suoding' in name_lower:
            click_center(recognizer, r)
            state.consecutive_challenge = 0
            state.last_clicked_tiaozhan = False
            continue

        if any(x in name_lower for x in IMAGE_NAMES):
            click_center(recognizer, r)
            state.consecutive_challenge = 0
            state.last_clicked_tiaozhan = False
            continue

        if 'buji' in name_lower:
            click_xy(recognizer, BUJI_CLICK_X, BUJI_CLICK_Y)
            state.consecutive_challenge = 0
            state.last_clicked_tiaozhan = False
            continue

        if 'xyc' in name_lower:
            click_xy(recognizer, XYC_CLICK_X, XYC_CLICK_Y)
            state.consecutive_challenge = 0
            state.last_clicked_tiaozhan = False
            continue

        if 'syc' in name_lower:
            click_xy(recognizer, SYC_CLICK_X, SYC_CLICK_Y)
            state.consecutive_challenge = 0
            state.last_clicked_tiaozhan = False
            continue

        if ('tiaozhan' in name_lower or 'tiaoszhan' in name_lower) and not has_suoding:
            click_center(recognizer, r)
            if count_challenge(ctx) != COUNT_OK:
                stop = True
                break
            continue

        if 'jixu' in name_lower:
            click_center(recognizer, r)
            state.consecutive_challenge = 0
            state.last_clicked_tiaozhan = False
            continue

        # jiangli / jiangli2 都点通用坐标
        if 'jiangli' in name_lower:
            click_xy(recognizer)
            state.consecutive_challenge = 0
            state.last_clicked_tiaozhan = False
            continue

    return SceneResult(stop=stop)
