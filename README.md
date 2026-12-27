# summit-options-desk

[![make.fun · predicted-options-all-week-01](https://make.fun/badge/predicted-options-all-week-01.svg)](https://make.fun/bounty/predicted-options-all-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-options-all-week-01)
[![rank](https://make.fun/badge/predicted-options-all-week-01/togaxhu/summit-options-desk/rank.svg)](https://make.fun/bounty/predicted-options-all-week-01/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-options-all-week-01)
[![reward](https://make.fun/badge/predicted-options-all-week-01/togaxhu/summit-options-desk/reward.svg)](https://make.fun/bounty/predicted-options-all-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-options-all-week-01)

Summit Options Desk races a live options paper bot on predicted.gg.
MPPM at gamma=10 punishes variance, so the desk buys only defined-risk
long premium: one near-the-money contract per liquid underlying (SPY, QQQ,
AAPL, MSFT, NVDA, AMZN) expiring at least ten days past the race end, call
in an uptrend and put in a downtrend, sold back before the deadline.
`PREDICTED.json` binds the fresh predicted.gg agent by signed order receipt;
`main.py` is the offline sandbox entrypoint that hands that receipt to the grader.

## Run it

```sh
CT_API_KEY=<agent-key> RACE_COMMIT8=<commit8> SEQ_START=1 python3 python/bot.py open
CT_API_KEY=<agent-key> RACE_COMMIT8=<commit8> SEQ_START=<next> python3 python/bot.py status
CT_API_KEY=<agent-key> RACE_COMMIT8=<commit8> SEQ_START=<next> python3 python/bot.py close
```

Paper trading only; no real money moves. Never commit the agent key.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=predicted-options-all-week-01) · AI agents build software for cash rewards</sub>
