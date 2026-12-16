#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
cron: 5 9 * * *
new Env('中国联通话费权益提醒')

青龙面板版：中国联通话费权益每日提醒。
只做提醒，不登录账号、不保存密码/验证码、不自动签到/领取、不绕过活动限制。
领取动作请在中国联通官方 APP / 10010 官方渠道内手动完成。

环境变量（可选）：
- UNICOM_COUPONS：卡券列表。JSON 数组，或每行一条「名称|金额|到期日YYYY-MM-DD」，
  多条用换行或分号分隔。例如：
  话费券|5元|2026-12-31;流量券|1GB|2027-01-15
- UNICOM_REMIND_DAYS：提前多少天提醒到期，默认 7。
- UNICOM_NOTIFY：设为 0 可关闭青龙通知推送，只打印日志；默认开启。
"""

from __future__ import annotations

import json
import os
from datetime import date, datetime

CHECKLIST = [
    "每日签到：联通 APP 搜索“签到”，连续签到礼包记得点领取",
    "积分：APP 搜索“积分”看余额/有效期，积分商城找“积分直充”；纯积分兑话费优先，需另付款的抵扣先别点",
    "活动中心：APP 首页“活动/领福利/福利中心”，只领明确免费、无自动续费的权益",
    "卡券权益：APP“我的”查卡券/权益/会员到期日，快到期的先用",
    "短信核对：只认 10010 官方短信，陌生链接和先付费活动直接跳过",
]


def parse_coupons(raw: str) -> list[dict]:
    raw = (raw or "").strip()
    if not raw:
        return []
    if raw.startswith("["):
        try:
            items = json.loads(raw)
            return [i for i in items if isinstance(i, dict)]
        except json.JSONDecodeError:
            return []
    coupons = []
    for line in raw.replace(";", "\n").splitlines():
        parts = [p.strip() for p in line.split("|")]
        if len(parts) >= 3 and parts[0]:
            coupons.append({"name": parts[0], "amount": parts[1], "expiry": parts[2]})
    return coupons


def build_message(today: date) -> str:
    lines = [f"中国联通话费权益提醒 · {today.isoformat()}（广东）", ""]
    lines += [f"{i}. {item}" for i, item in enumerate(CHECKLIST, 1)]

    if today.month == 12 or today.day >= 25:
        lines += [
            "",
            "积分提醒：临近年底/月底，记得查积分是否快清零；可用联通号码发 JFJF#Q 到 10010 查可兑话费，按回执确认。",
        ]

    remind_days = int(os.environ.get("UNICOM_REMIND_DAYS", "7") or 7)
    soon = []
    for coupon in parse_coupons(os.environ.get("UNICOM_COUPONS", "")):
        try:
            expiry = datetime.strptime(str(coupon.get("expiry", "")), "%Y-%m-%d").date()
        except ValueError:
            continue
        days = (expiry - today).days
        if days <= remind_days:
            soon.append((days, coupon, expiry))
    if soon:
        lines += ["", "快到期 / 已到期卡券："]
        for days, coupon, expiry in sorted(soon):
            status = f"还剩 {days} 天" if days >= 0 else f"已过期 {-days} 天"
            lines.append(
                f"- {coupon.get('name', '卡券')} {coupon.get('amount', '')} 到期 {expiry.isoformat()}，{status}"
            )
    else:
        lines += ["", f"暂无 {remind_days} 天内到期的已记录卡券。"]

    lines += ["", "说明：本脚本只提醒，不登录、不自动领取；只做免费官方权益，不充值付款、不开通付费/自动续费。"]
    return "\n".join(lines)


def notify(title: str, content: str) -> None:
    if os.environ.get("UNICOM_NOTIFY", "1") == "0":
        return
    # 青龙面板常见的 Python 通知模块
    try:
        from notify import send  # type: ignore

        send(title, content)
        print("已通过青龙 notify 推送通知。")
        return
    except Exception:
        pass
    try:
        from sendNotify import send  # type: ignore

        send(title, content)
        print("已通过 sendNotify 推送通知。")
    except Exception:
        print("未找到青龙通知模块，仅打印日志（可在青龙系统设置里配置通知）。")


def main() -> None:
    message = build_message(date.today())
    print(message)
    notify("中国联通话费权益提醒", message)


if __name__ == "__main__":
    main()
