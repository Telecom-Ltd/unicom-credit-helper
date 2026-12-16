#!/usr/bin/env python3
"""中国联通话费权益合规助手。

只做本地清单、卡券到期提醒和领取记录，不登录账号、不保存密码/验证码，
不自动签到、不自动领取、不绕过任何活动限制。领取动作请在中国联通官方
APP / 10010 官方渠道内手动完成，并以页面实际规则为准（各省活动不同）。
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path

DEFAULT_DATA = Path(__file__).with_name("data.json")

DAILY_CHECKLIST = [
    ("每日签到", "中国联通 APP 首页搜索“签到”，领取当日奖励；连续签到礼包记得点“领取”。"),
    ("积分抵扣/直充", "APP“交话费”页看积分抵扣（1/3/5/10 元档，每月最高抵 10 元）；再搜“积分”看积分商城直充，选更划算的。"),
    ("短信积分兑换", "年底前用联通号码发 JFJF#Q 到 10010 查可兑话费，按回执确认；只认 10010 回执。"),
    ("活动中心", "APP 首页“活动 / 领福利 / 福利中心”，只领官方页面明确可领、且不需开通付费业务的权益。"),
    ("卡券与权益", "APP“我的”里查看卡券、权益、会员到期日，优先用快到期的；会员权益常需每月手动领。"),
    ("充值支付立减", "真要充值时，在联通 APP 支付页依次试云闪付绑定的中行/招行/工行/建行等卡和数字人民币，确认立减后再付款。"),
    ("支付宝/微信比价", "支付宝搜“充话费”、微信“我→服务→手机充值”看话费券，和联通 APP 同金额比实付。"),
    ("10010 短信核对", "只认 10010 官方短信；陌生链接、要先付费才能领的活动直接跳过。"),
]

CHANNELS = [
    ("官方自有", "APP 每日签到/签到话费券", "APP 搜索“签到”", "小额流量/话费券/积分", "每日；连续礼包要点领取"),
    ("官方自有", "APP 交话费积分抵扣", "APP“交话费”页", "100/300/500/1000 积分抵 1/3/5/10 元，每月最高 10 元", "每月；年底前处理快清零积分"),
    ("官方自有", "短信积分兑换", "发 JFJF#Q 到 10010", "按本省回执兑话费", "每月查，12 月必查；只认 10010 回执"),
    ("官方自有", "积分商城/积分直充", "APP 搜索“积分”", "积分兑话费或礼品", "与交话费抵扣比价后选一"),
    ("官方自有", "活动中心/福利中心", "APP 首页活动/领福利", "新人/节日/问卷/生日权益", "每周；看清是否付费或自动续费"),
    ("官方自有", "流量银行", "APP“流量银行”", "任务攒流量包", "每周；减少流量超支"),
    ("官方自有", "卡券/权益/会员", "APP“我的”", "话费券/流量券/会员权益", "每周，月底必查到期"),
    ("官方自有", "网上营业厅", "10010.com 充值交费/账单", "充值活动与账单核查", "每月出账后"),
    ("官方自有", "微信官方公众号", "“中国联通”及省分公众号菜单", "推送活动/菜单权益", "只从公众号菜单进入"),
    ("官方自有", "10010 客服/营业厅", "拨打 10010 或自营厅", "星级/生日/套餐/积分核查", "每季度或账单异常时"),
    ("支付叠加", "云闪付+中国银行", "联通 APP 支付页选云闪付/中行", "公开汇总：满30减2-10元，月限1次，到2026-12-31", "支付页确认立减再付款"),
    ("支付叠加", "云闪付+招商银行储蓄卡", "联通 APP 支付页选云闪付/招行", "公开汇总：满9.9减1元，月限2次，到2027-01-31", "支付页确认立减再付款"),
    ("支付叠加", "云闪付+工行/建行等", "联通 APP 支付页切换银行卡", "随机小额立减，名额制", "只选当下立减最高的一张"),
    ("支付叠加", "数字人民币钱包", "联通 APP 支付页", "阶段性立减", "有明确立减再用"),
    ("支付叠加", "沃支付", "APP 支付页/沃支付官方公告", "以官方活动为准", "不点第三方返现链接"),
    ("支付叠加", "支付宝充话费", "支付宝搜“充话费”", "立减专区/会员积分券", "与联通 APP 同金额比价"),
    ("支付叠加", "微信手机充值", "微信我→服务→手机充值", "偶有话费券/金币兑换", "与联通 APP 同金额比价"),
    ("长期省钱", "套餐与优惠期复核", "APP 套餐详情/账单/10010", "避免优惠期后原价扣费", "到期前一个月处理"),
    ("长期省钱", "自动充值/余额提醒", "APP/支付宝/微信设置", "防停机、防临时原价充值", "金额别设太高，保留立减机会"),
]


def load_data(path: Path) -> dict:
    if not path.exists():
        return {"coupons": [], "claims": []}
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    data.setdefault("coupons", [])
    data.setdefault("claims", [])
    return data


def save_data(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def parse_date(text: str) -> date:
    return datetime.strptime(text, "%Y-%m-%d").date()


def cmd_today(args: argparse.Namespace) -> None:
    data = load_data(args.data)
    today = date.today()
    print(f"中国联通话费权益清单 · {today.isoformat()}")
    print("说明：本脚本只提醒和记账，不登录、不自动领取；请在官方 APP 内手动操作。\n")
    for i, (title, hint) in enumerate(DAILY_CHECKLIST, 1):
        print(f"{i}. {title}\n   {hint}")
    soon = []
    for coupon in data["coupons"]:
        try:
            expiry = parse_date(coupon["expiry"])
        except Exception:
            continue
        days = (expiry - today).days
        if days <= 7:
            soon.append((days, coupon))
    if soon:
        print("\n快到期 / 已到期卡券：")
        for days, coupon in sorted(soon):
            status = f"还剩 {days} 天" if days >= 0 else f"已过期 {-days} 天"
            print(f"- {coupon['name']}（{coupon.get('amount', '')}）到期 {coupon['expiry']}，{status}")
    else:
        print("\n暂无 7 天内到期的已记录卡券。")


def cmd_channels(args: argparse.Namespace) -> None:
    print("中国联通话费权益渠道总表（公开渠道整理，2026-12-16）")
    print("登录后个人权益、各省专属活动和银行名额以本人 APP / 支付页实际显示为准。\n")
    current = None
    for category, name, entry, benefit, caution in CHANNELS:
        if category != current:
            current = category
            print(f"[{category}]")
        print(f"- {name}\n  入口：{entry}\n  收益：{benefit}\n  注意：{caution}")
    print("\n红线：慢充/深折代充、积分清零钓鱼短信、向陌生人提供验证码或服务密码、多账号或漏洞利用，一律不碰。")


def cmd_add_coupon(args: argparse.Namespace) -> None:
    parse_date(args.expiry)  # validate
    data = load_data(args.data)
    data["coupons"].append(
        {"name": args.name, "amount": args.amount, "expiry": args.expiry, "note": args.note}
    )
    save_data(args.data, data)
    print(f"已记录卡券：{args.name} {args.amount}，到期 {args.expiry}")


def cmd_coupons(args: argparse.Namespace) -> None:
    data = load_data(args.data)
    if not data["coupons"]:
        print("还没有记录卡券。用 add-coupon 添加，例如：")
        print('  python3 unicom_credit_helper.py add-coupon --name "话费券" --amount "5元" --expiry 2026-12-31')
        return
    today = date.today()
    for coupon in sorted(data["coupons"], key=lambda c: c.get("expiry", "")):
        try:
            days = (parse_date(coupon["expiry"]) - today).days
            status = f"还剩 {days} 天" if days >= 0 else f"已过期 {-days} 天"
        except Exception:
            status = "日期格式异常"
        note = f"；{coupon['note']}" if coupon.get("note") else ""
        print(f"- {coupon['name']} {coupon.get('amount', '')} 到期 {coupon.get('expiry', '')}（{status}）{note}")


def cmd_log_claim(args: argparse.Namespace) -> None:
    claim_date = args.date or date.today().isoformat()
    parse_date(claim_date)
    data = load_data(args.data)
    data["claims"].append(
        {"date": claim_date, "amount": args.amount, "source": args.source, "note": args.note}
    )
    save_data(args.data, data)
    print(f"已记录领取：{claim_date} {args.source} {args.amount:g} 元")


def cmd_summary(args: argparse.Namespace) -> None:
    data = load_data(args.data)
    if not data["claims"]:
        print("还没有领取记录。用 log-claim 记录每次实际到账的话费/权益金额。")
        return
    by_month: dict[str, float] = defaultdict(float)
    by_source: dict[str, float] = defaultdict(float)
    for claim in data["claims"]:
        by_month[str(claim["date"])[:7]] += float(claim["amount"])
        by_source[str(claim["source"])] += float(claim["amount"])
    print("按月汇总：")
    for month in sorted(by_month):
        print(f"- {month}: {by_month[month]:g} 元")
    print("按来源汇总：")
    for source in sorted(by_source):
        print(f"- {source}: {by_source[source]:g} 元")
    print(f"累计：{sum(by_month.values()):g} 元")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="中国联通话费权益合规助手（本地清单/提醒/记账）")
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA, help="本地数据文件路径")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("today", help="显示今日手动领取清单和快到期卡券").set_defaults(func=cmd_today)
    sub.add_parser("channels", help="列出全部公开渠道总表").set_defaults(func=cmd_channels)

    p = sub.add_parser("add-coupon", help="记录一张话费券/权益券")
    p.add_argument("--name", required=True)
    p.add_argument("--amount", default="")
    p.add_argument("--expiry", required=True, help="YYYY-MM-DD")
    p.add_argument("--note", default="")
    p.set_defaults(func=cmd_add_coupon)

    sub.add_parser("coupons", help="列出已记录卡券").set_defaults(func=cmd_coupons)

    p = sub.add_parser("log-claim", help="记录一次实际到账")
    p.add_argument("--amount", type=float, required=True, help="金额（元）")
    p.add_argument("--source", required=True, help="来源，如：积分直充、签到、活动中心")
    p.add_argument("--date", default="", help="YYYY-MM-DD，默认今天")
    p.add_argument("--note", default="")
    p.set_defaults(func=cmd_log_claim)

    sub.add_parser("summary", help="汇总已领取金额").set_defaults(func=cmd_summary)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
