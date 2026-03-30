Echo Game
一个基于 Python + Pygame 的 2D 动作原型。
核心机制是“回声分身”：记录玩家最近 3 秒输入，并在释放后自动重放，形成协同输出。

项目亮点
回声重放机制：记录并回放玩家输入
波次战斗：敌人数量与强度随波次提升
三选一强化：每 3 波进入强化选择
打击反馈：命中停顿、屏幕震动、粒子特效
完整 UI 流程：主菜单、规则页、设置页、暂停与结算
玩法说明
目标：清空每一波敌人并尽可能生存更久
敌人会追踪玩家，接触会造成伤害
生命归零后游戏结束，可快速重开
每过 3 波可选择一次强化（射速、生命、回声冷却）
操作说明
移动：W A S D 或 方向键
射击：鼠标左键
释放回声：空格
暂停：Esc
菜单确认：回车 或 空格
全屏切换：F11
技术栈
Python 3.11+
Pygame 2.x
Pytest（测试）
快速开始
克隆项目并进入目录

安装依赖

pip install pygame pytest

从项目根目录运行

python -m src.main

测试
运行单元测试：

当前示例测试见 test_input_recorder.py。

打包（可选）
项目包含 PyInstaller 打包配置 EchoGame.spec。

示例命令：
pyinstaller [EchoGame.spec](http://_vscodecontentref_/3)

目录结构
入口：main.py
游戏主循环与状态机：game.py
参数配置：config.py
实体：
玩家 player.py
敌人 enemy.py
子弹 bullet.py
回声 echo.py
房间与刷怪模板：rooms.py
输入记录系统：input_recorder.py
HUD：hud.py
已知环境
当前开发环境以 Windows 为主
代码内包含中文字体回退逻辑，优先使用系统 CJK 字体