"""活动爬塔场景处理。

点击方式见 ``png/hdpt``：

- suoding / tiaozhan / jixu：点击图片坐标
- suoding 在图片坐标基础上再向左偏移 10 像素
- dati（答题）：点击图片坐标 → 点击两个选项坐标之一 → 点击收尾坐标，
  每次点击间隔 0.8s
- huizhi：点击图片坐标 → 点击 (1088, 620) → 点击 (1188, 54)，
  每次点击间隔 0.8s
- jiangli：点击通用坐标
- likai：点击固定坐标 (750, 438)
- exit：视为任务完成，直接停止运行

分支优先级：exit > likai > jixu4 > dati > huizhi > suoding > tiaozhan > jixu > jiangli。
likai 与 jixu4 同时出现时只点 likai；jixu4 优先于其它 jixu 变体。
suoding 与 tiaozhan 同时出现时只点 suoding。

tiaozhan / huizhi / dati 计入运行次数；连续点击不记录次数，连续 4 次未识别到
其它画面视为异常并结束运行。连续点击 jixu 4 次未识别到其它画面同样视为异常并
结束运行。
"""

from __future__ import annotations

import random
import time

from scenes.scene_api import SceneResult
from scenes.scene_common import COUNT_OK, click_center, click_xy, count_challenge, log_results

# 连续点击继续多少次视为异常
CONTINUE_ANOMALY_LIMIT = 4
# suoding 点击相对图片中心的横向偏移（负值向左）
SUODING_OFFSET_X = -10
# 答题：两个候选选项坐标与收尾坐标
DATI_OPTIONS = ((528, 326), (528, 448))
DATI_FINAL = (543, 564)
# huizhi：点击图片坐标后的两个固定坐标
HUIZHI_CLICKS = ((1088, 620), (1188, 54))
# likai 固定点击坐标
LIKAI_CLICK = (750, 438)
# 多步点击之间的间隔（秒）
CLICK_INTERVAL = 0.8


def _find_first(results, keyword):
    """返回第一个名字含 ``keyword`` 的识别结果。"""
    for r in results:
        if keyword in r['name'].lower():
            return r
    return None


def _handle_dati(ctx, result):
    """答题：题目图片坐标 → 两个选项坐标之一 → 收尾坐标，每次间隔 0.8s。"""
    recognizer = ctx.recognizer
    click_center(recognizer, result)
    time.sleep(CLICK_INTERVAL)
    option_x, option_y = random.choice(DATI_OPTIONS)
    ctx.log(f"  答题选项: ({option_x}, {option_y})")
    click_xy(recognizer, option_x, option_y)
    time.sleep(CLICK_INTERVAL)
    click_xy(recognizer, *DATI_FINAL)


def _handle_huizhi(ctx, result):
    """huizhi：图片坐标 → (1088, 620) → (1188, 54)，每次间隔 0.8s。"""
    recognizer = ctx.recognizer
    click_center(recognizer, result)
    time.sleep(CLICK_INTERVAL)
    click_xy(recognizer, *HUIZHI_CLICKS[0])
    time.sleep(CLICK_INTERVAL)
    click_xy(recognizer, *HUIZHI_CLICKS[1])


def handle_scene(ctx):
    """处理一轮识别结果：suoding 优先，tiaozhan 计入运行次数。"""
    state = ctx.state
    recognizer = ctx.recognizer
    results = ctx.results

    log_results(results, ctx.log)

    # 识别到 exit 视为任务完成，直接停止运行
    if _find_first(results, 'exit') is not None:
        ctx.log("识别到exit，任务完成，停止运行")
        recognizer.stop_reason = "image"
        recognizer.stop()
        return SceneResult(stop=True)

    # likai 优先级最高（仅低于 exit）：与 jixu4 同时出现时只点 likai
    likai = _find_first(results, 'likai')
    if likai is not None:
        click_xy(recognizer, *LIKAI_CLICK)
        state.consecutive_challenge = 0
        state.consecutive_continue = 0
        state.last_clicked_tiaozhan = False
        return SceneResult(stop=False)

    # jixu4 优先于其它 jixu 变体
    jixu4 = _find_first(results, 'jixu4')
    if jixu4 is not None:
        click_center(recognizer, jixu4)
        state.consecutive_challenge = 0
        state.last_clicked_tiaozhan = False
        state.consecutive_continue += 1
        if state.consecutive_continue >= CONTINUE_ANOMALY_LIMIT:
            ctx.log(f"连续点击继续{CONTINUE_ANOMALY_LIMIT}次未识别到其它画面，视为异常，停止运行")
            recognizer.stop_reason = "anomaly"
            return SceneResult(stop=True)
        return SceneResult(stop=False)

    # 答题弹窗优先处理，计入运行次数
    dati = _find_first(results, 'dati')
    if dati is not None:
        _handle_dati(ctx, dati)
        state.consecutive_continue = 0
        if count_challenge(ctx, label="运行次数", action="运行") != COUNT_OK:
            return SceneResult(stop=True)
        return SceneResult(stop=False)

    # huizhi 处理，计入运行次数
    huizhi = _find_first(results, 'huizhi')
    if huizhi is not None:
        _handle_huizhi(ctx, huizhi)
        state.consecutive_continue = 0
        if count_challenge(ctx, label="运行次数", action="运行") != COUNT_OK:
            return SceneResult(stop=True)
        return SceneResult(stop=False)

    # 优先点击 suoding；与 tiaozhan 同时出现时只点 suoding
    suoding = _find_first(results, 'suoding')
    if suoding is not None:
        cx, cy = suoding['center']
        click_xy(recognizer, cx + SUODING_OFFSET_X, cy)
        state.consecutive_challenge = 0
        state.consecutive_continue = 0
        state.last_clicked_tiaozhan = False
        return SceneResult(stop=False)

    tiaozhan = _find_first(results, 'tiaozhan')
    if tiaozhan is not None:
        click_center(recognizer, tiaozhan)
        state.consecutive_continue = 0
        if count_challenge(ctx, label="运行次数", action="运行") != COUNT_OK:
            return SceneResult(stop=True)
        return SceneResult(stop=False)

    jixu = _find_first(results, 'jixu')
    if jixu is not None:
        click_center(recognizer, jixu)
        state.consecutive_challenge = 0
        state.last_clicked_tiaozhan = False
        state.consecutive_continue += 1
        if state.consecutive_continue >= CONTINUE_ANOMALY_LIMIT:
            ctx.log(f"连续点击继续{CONTINUE_ANOMALY_LIMIT}次未识别到其它画面，视为异常，停止运行")
            recognizer.stop_reason = "anomaly"
            return SceneResult(stop=True)
        return SceneResult(stop=False)

    # jiangli 点击通用坐标
    jiangli = _find_first(results, 'jiangli')
    if jiangli is not None:
        click_xy(recognizer)
        state.consecutive_challenge = 0
        state.consecutive_continue = 0
        state.last_clicked_tiaozhan = False
        return SceneResult(stop=False)

    return SceneResult(stop=False)
