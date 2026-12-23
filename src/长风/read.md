# 长风 v2 · CM-21 战壕护理员

[下载完整 IAS 包](../../IAS/长风_v2_CM-21_IAS.zip) · [校验值](../../SHA256SUMS) · [面部近景](preview/detail.png)

| 全身预览 | 腰间挂饰 |
| --- | --- |
| ![长风弯臂姿势](preview/flex.png) | ![腰带下方的花结和流苏](preview/pendant.png) |

预览来自 Blender，游戏内光照和动态效果会有差异。

## 安装

1. 准备 IAS Patch 和 RC3.7.20 或更高版本的物理解算。
2. 停用旧版长风及其他占用 CM-21 同一部位的替换包，直接导入完整 ZIP。
3. 穿戴 CM-21 战壕护理员护甲和头盔。军械库沿用原版预览。

v2 与 v1 共用模组标识。更新时请移除管理器中的旧包，再导入 v2。

## 工程

[原始素材](source/长风.zip) · [导入工程](analysis/manuka_source.blend) · [最终绑定工程](analysis/v10.blend) · [专用脚本](scripts/) · [共享转换工具](../skills/mhw-to-hd2-ias/SKILL.md)

- [网格与骨架](scripts/changfeng_fit.py)按权重分配双臂和衣袖。成品排除了与主体重叠的另一套全身网格，原始素材保留完整。
- [透明边界](scripts/changfeng_mask.py)根据底色贴图裁切眼周、刘海和衣领。
- [裙摆权重](scripts/stride_fit.py)让左右裙片分别跟随同侧大腿，并给裙内留出活动空间。
- [挂饰绑定](scripts/changfeng_pendant.py)让花结和流苏跟随前裙片，取消独立摆动。两种体型各有 22 条物理链。

[IAS 校验](analysis/validation.json) · [交付检查](analysis/delivery_audit.json) · [肩部测试](analysis/pose_check.json) · [挂饰测试](analysis/pendant_check.json)

[跑步测试](analysis/run.json)覆盖左右腿交替前摆及裙摆前后摆动。54 组离线姿势均未检测到腿部与外裙相交。每行依次记录前摆角、后摆角、左右方向、裙摆角、腿裙相交数和挂饰相交数。游戏内表现仍需实测。

除缝入腰带的绳头外，挂饰外露部分在八组离线姿势下未检测到与衣裙相交。

## 重建

Windows 环境需另备 Python、MHW-IAS 工具目录、Blender 4.5.3、相关插件、IAS Worker、参考模板和匹配的游戏数据。将环境变量 `MHW_IAS_HOME` 指向工具目录，`HD2_GAME_ROOT` 指向游戏安装目录。保留仓库内的共享工具和参考 IAS 包。

在仓库根目录运行 `python src/长风/scripts/build_changfeng.py`。脚本会新建 `jobs/ChangfengCM21Run1`，已有同名作业时停止以保护原工程。成品保存在该作业的 `dist` 目录。`v10.blend` 的编号指转换阶段，公开版本以 IAS 目录中的文件名为准。
