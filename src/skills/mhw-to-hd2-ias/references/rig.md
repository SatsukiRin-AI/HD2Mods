# 适配检查

- 特莉波卡 pl105_0000 的 arm 承载头部，body 承载手臂。9 个来源材质对应 7 张底色贴图。arm 的 1–4 依次是 shipin、yanjing、lian、tofa。body 的 1–3 是 bodyEM、yifu、shipin。leg 和 wst 的 1 分别用 yifu、pif。颜色混合图 snow_Col_CMM 不作为底色。脸部和身体使用现有配置 的补光起点，游戏效果按模型复核。
- 特莉波卡的 body、arm、wst 分别有 9、2、1 条链，leg 无 CTC。当前模板的手臂分支读取链，未自动附加 arm 的 CCL。碰撞效果需另查。单个 Unit 的骨骼数不得超过 SDK 的 256 上限。检查共享骨骼重名、侧别和零权重链。
- 使用原版军械库预览。保留两个装备 package 和私有 Unit，移除预览宿主及 nativeMenu 映射。成品不覆盖原版 Unit，军械库可能只显示原装备。避免叠加普通替换包。
- 归档中的 snow/scripts 用作只读模板和历史记录，个别旧脚本有绝对路径。由 pipeline.py 和 stages.py 为新任务生成独立脚本，不直接运行旧版清理或导出脚本。必要时在作业副本中修改。
