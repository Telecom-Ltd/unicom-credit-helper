# 中国联通话费权益合规助手

这是一个本地小脚本，用来减少漏领：每日清单、卡券到期提醒、领取记账。

它**不会**登录你的联通账号，不保存密码或验证码，不自动签到/领取，不绕过活动限制。所有领取动作请在中国联通官方 APP 或 10010 官方渠道内手动完成；各省活动和入口可能不同，以 APP 实际页面规则为准。

## 用法

```bash
cd ~/workspace/unicom-credit-helper

# 今日清单
python3 unicom_credit_helper.py today

# 全部公开渠道总表（详见 CHANNELS.md）
python3 unicom_credit_helper.py channels

# 记录一张快到期的话费券
python3 unicom_credit_helper.py add-coupon --name "话费券" --amount "5元" --expiry 2026-12-31

# 查看卡券
python3 unicom_credit_helper.py coupons

# 记录一次实际到账
python3 unicom_credit_helper.py log-claim --amount 10 --source "积分直充"

# 汇总到底省了多少
python3 unicom_credit_helper.py summary
```

数据默认保存在同目录的 `data.json`（首次写入时创建）。

青龙面板版见 `unicom_qinglong.py` 和 `QINGLONG.md`：每天 09:05 推送清单与卡券到期提醒，支持青龙通知。

## 每日手动入口提示

1. 中国联通 APP 首页搜索“签到”，完成每日签到，连续签到礼包记得点领取。
2. APP 内搜索“积分”，进积分商城看“积分直充 / 话费充值”是否够兑换。
3. APP 首页“活动 / 领福利 / 福利中心”，只领官方页面明确可领的权益。
4. APP“我的”里查看卡券、权益到期日，优先使用快到期的。
5. 只认 10010 官方短信；陌生链接、要求先付费才能领取的活动直接跳过。
