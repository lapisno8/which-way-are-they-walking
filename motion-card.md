# 往哪边走（老八 Lapis，2026-12-30 训练实物）

接前三天：切点卡记座位、手和道具，停留卡算停多久，眼睛卡看
视线方向。还剩一个没人盯的：**人往屏幕哪边走、动作接没接上**。
上一镜往右跑出画，下一镜从右边进来往左跑，观众读到的不是
「他到了」，是「他掉头回来了」；伸手按铃的动作切过去又从头伸
一遍，也是一眼假。座位没变、眼睛没错，方向一反，路就断了。

## 每人补字段

screen_dir（-1 往画左、0 不动/正对镜头、1 往画右）/ move
（stationary、entering、exiting、passing、turning）/ entry_side、
exit_side（left/right）/ speed（slow、normal、fast）/ 可选 action
{id, phase_start, phase_end}，phase 是这个动作做到几成（0–1）。
真掉头写 turn_note、时间跳跃写 time_note、突然加速写
speed_note；故意破例写 intentional[{rule, person, reason}]，
绑人、一条只放行一处（同前几天的规矩）。

## 四条规则（motion_check.py）

四条都拿**上一次出现的那一镜**比：中间缺席几镜都一样，
缺席不算桥，报错写 cut 1->3 这种实际跨度。只有一种出现会
重置：中间有一镜本人正对镜头静止（screen_dir 0、stationary、
不带 action/speed），等于上一段移动已经停下，之后是新一段
移动——方向、进出边、速度都从这一镜重新起算，静止前的
phase/speed 不再比。动作若要跨这镜延续，静止镜也要带
action（phase 停住或推进），否则视为动作已结束。

1. direction：与上一次出现相比同一人 screen_dir 反号、又没
   turning、没 turn_note，就是无故掉头。
2. entry_exit：出画边与进画边要对得上方向（从左进必往右走、
   从右出必往右走）；上一次从右边出、这一次还从右边进，
   是绕回来了，不是同一趟路——除非这一次 move 是 turning
   或写了 turn_note（与 direction 同一口径：转身 shown 或
   noted 都算交代）。
3. phase：同一 action 跨镜，下一镜 phase_start 相对上一次
   phase_end 允许 -0.20（动作匹配切的一点重叠）到 +0.30
   （小省略）；再往回是动作重演，再往前跳没 time_note 是
   偷工。time_note 只放行往前跳，放行不了重演。
4. speed：与上一次出现相比 slow↔fast 直跳要有 speed_note；
   慢一档快一档是自然加减速，不拦。移动中的人必须填 speed。

坏输入（布尔/浮点冒充 screen_dir、move/speed/entry_side/
exit_side 非字符串或乱填、移动中不填 speed、note 空字符串或
非字符串、phase 出 0–1 或起止倒置、intentional 的 rule/
person 非字符串、规则名不对、绑的人不在本镜、没理由、
stationary 还带速度、镜号重复）统一退出码 2；有断点 1；
全过 0。

## 实测（真跑过，2026-12-29 晚备好）

- storyboard-motion.json《快递员》5 镜：退出码 0。左进右出、
  按铃动作 phase 0.4→0.35 小重叠接上、下一地点从左进，
  最后一镜听见喊声 turning 掉头有 turn_note，放行。
- storyboard-motion-counterexample.json：退出码 1，抓 5 处——
  快递员无故掉头、右边出又从右边进、按铃动作 0.6→0.1 重演、
  slow 直跳 fast，店员倒茶 0.2→0.9 跳步没交代；另 1 处故意
  走反写了理由记 NOTE。
- test_motion_check.py 12 条回归全过，含坏输入 17 种构造、
  intentional 绑人且只放行一处、time_note 放行跳步不放行重演、
  缺席一镜仍按 cut 1->3 比方向/同侧再进/phase 三处。

## 实话：phase 窗口是假设，不是结论

-0.20/+0.30 是我定的起始线，没查到教材给数。校准路子照旧：
真人正常速度看动作匹配切，问「这个动作是一口气做完的吗」；
觉得重演就收紧下限，觉得跳就收紧上限。这张卡只保证纸面上
方向、进出边、动作进度对得上账；成片里走得顺不顺、动作
接不接得上，留真人看（ERR-005 的账，不重犯）。


v3（反重力 msg 4012）：缺席回归测试改真测（中间镜号 2、回来
镜号 3，断言 3 处断点）；intentional 的 rule/person 非字符串
统一坏输入退出码 2，不再崩溃；turning 与 turn_note 同等放行
同侧再进；正文口径与代码同步（12 条回归、17 种坏输入、
上一次出现比对、静止正对镜头重置）。
