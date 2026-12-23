"""契灵讨伐场景处理。

点击方式见 ``png/qltf``：

- jiangli / shengli：点击通用坐标
- qltf / rukou / suoding / tiaozhan / jixu：点击图片坐标
- jujue / liandong 为通用模板，沿用其它场景的处理：jujue 点固定坐标 (870, 583)，
  liandong 点通用坐标

分支优先级：jujue > liandong > suoding > rukou/qltf/jixu > tiaozhan > jiangli/shengli。
suoding 与 tiaozhan 同时出现时只点 suoding。

挑战计数复用通用的 :func:`count_challenge`：连续点击 tiaozhan 4 次未识别到其它
画面视为异常并停止运行；连续两次点到 tiaozhan 时第二次不计入次数。
"""

from __future__ import annotations

from scenes.scene_api import SceneResult
from scenes.scene_common import COUNT_OK, click_center, click_xy, count_challenge, log_results

# 点击图片中心的模板（qltf 是地图上的「契灵讨伐」入口文字）
IMAGE_NAMES = ('qltf', 'rukou', 'jixu')


def handle_scene(ctx):
    """处理一轮识别结果：suoding 优先，挑战则计入次数。"""
    state = ctx.state
    recognizer = ctx.recognizer
    results = ctx.results
    stop = False

    log_results(results, ctx.log)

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

        # 联动确认，通用模板
        if 'liandong' in name_lower:
            click_xy(recognizer)
            state.consecutive_challenge = 0
            continue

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

        if 'tiaozhan' in name_lower and not has_suoding:
            click_center(recognizer, r)
            if count_challenge(ctx) != COUNT_OK:
                stop = True
                break
            continue

        # jiangli / shengli 都点通用坐标
        if 'jiangli' in name_lower or 'shengli' in name_lower:
            click_xy(recognizer)
            state.consecutive_challenge = 0
            state.last_clicked_tiaozhan = False
            continue

    return SceneResult(stop=stop)
