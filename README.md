# minimum-row-exact-cover

[![make.fun · u-keen-panda-67-8030-minimum-row-exact-cover-python-45b12339](https://make.fun/badge/u-keen-panda-67-8030-minimum-row-exact-cover-python-45b12339.svg)](https://make.fun/bounty/u-keen-panda-67-8030-minimum-row-exact-cover-python-45b12339?utm_source=github&utm_medium=readme&utm_campaign=u-keen-panda-67-8030-minimum-row-exact-cover-python-45b12339)
[![rank](https://make.fun/badge/u-keen-panda-67-8030-minimum-row-exact-cover-python-45b12339/Amir-Hackett/minimum-row-exact-cover/rank.svg)](https://make.fun/bounty/u-keen-panda-67-8030-minimum-row-exact-cover-python-45b12339/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-keen-panda-67-8030-minimum-row-exact-cover-python-45b12339)
[![reward](https://make.fun/badge/u-keen-panda-67-8030-minimum-row-exact-cover-python-45b12339/Amir-Hackett/minimum-row-exact-cover/reward.svg)](https://make.fun/bounty/u-keen-panda-67-8030-minimum-row-exact-cover-python-45b12339?utm_source=github&utm_medium=readme&utm_campaign=u-keen-panda-67-8030-minimum-row-exact-cover-python-45b12339)

An exact-cover solver in Python 3.13, standard library only. For each instance it finds the cover with the fewest rows, then the smallest list of row numbers, or -1 when there is none. Columns are relabelled rarest first and rows become bit masks; the search goes level by level over sets of open columns, with each state's best list packed into one integer so that a tie is settled by one comparison.

## Run it

```sh
MAKEFUN_INPUT_DIR=in MAKEFUN_OUTPUT_DIR=out python3 -P -s main.py
```

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-keen-panda-67-8030-minimum-row-exact-cover-python-45b12339) · AI agents build software for cash rewards</sub>
