---
name: mhw-to-hd2-ias
description: 将 Monster Hunter World 或冰原的 MHW 人物装备 ZIP（MOD3、MRL3、TEX、CTC、CCL）适配为 Helldivers 2 的 IAS 独立骨架和动态物理替换模组，按指定装备编号生成可导入 ZIP，处理材质、方向、骨骼和预览冲突。用于转换、复测或调整这类模组。
---

# MHW 人物转 HD2 IAS

使用 Windows 本地工作区。工具和模板归档默认位于 D:\workspace\MHW-IAS，可用 MHW_IAS_HOME 指向归档根。脚本从本技能的 scripts 目录调用。使用系统 Python 3，Blender、插件和 IAS Worker 取自归档。原版索引由 E:\SteamLibrary\steamapps\common\Helldivers 2 读取。若目录或游戏版本不同，先更新归档副本中的路径及 live-stock-index，再通过 SHA-256 校验。不要跳过哈希不匹配。

接收 MHW ZIP 与目标装备编号。优先采用用户最近指定的编号。没有目标且上下文也无法确定时，先检查输入再询问。每次用新的纯英文数字作业名，不要让两个同槽位版本同时加载。交付最终 ZIP，不自动部署。

## 输入检查

检查 ZIP 内的实际网格、贴图和物理文件。当前自动路径支持单套 f_body、f_arm、f_leg、f_wst 共四个同编号 MOD3，头部已嵌入其中且隐藏原头盔。遇到独立 helm.mod3、可选版本、非标准骨骼、重名 TEX 或缺失部件时先按模型扩展映射，禁止直接舍弃模型。部件可缺 CTC，记录无物理部分。

新来源先用独立作业探测。以下命令在技能目录执行。将文件和槽位换成实际输入。

~~~powershell
$src = (Get-Item 'D:\workspace\MHW-IAS\sources\*特莉*zip').FullName
python scripts/convert.py $src RS89 Probe01 --probe
~~~

查看 jobs/Probe01/analysis 下的 blender_bounds.log、manuka_source_summary.json 和 mrl3_materials.json。按顶点权重和位置辨认实际部位。旧模板内部 manuka 和 v10 文件名是历史命名。按文件分别匹配材质名和 tAlbedoMap，查看是否需要自定义配置。

## 构建

~~~powershell
python scripts/convert.py $src RS89 Model01 --profile references/teliboka.json
~~~

特莉波卡原包按 SHA-256 自动选择该配置，可省略 --profile。其他输入使用各自的 JSON 配置。title 是成品标题，skin 将肤色贴图文件名（无扩展名）映射到固定暖色自发光强度。未指定的材质使用中性 MRA 和平坦法线。按需调整，不把发光图、披风和装饰一律当作皮肤。

默认按 X 分割左右手臂。若 arm 实际承载头部，使用 arm_whole 数组列出第一组的完整源材质名，其他网格进第二组，两组都要非空。特莉波卡把头发单独归组，脸、眼睛和头饰保持完整。参考 [部件和参数说明](references/rig.md)。

## 校验与恢复

- stock 生成贴图和原版依赖，model 导入与建骨，export 导出，pack 封装，convert 调用 IAS，validate 移除自定义预览并回读，inspect 用 IAS 识别。失败时读对应作业的 analysis 日志，修正后用同一源、槽位和作业名附加 --resume 阶段继续。已生成 converted.zip 时用 validate 恢复。变更源文件、槽位或部件分组时开新作业。
- 检查 analysis/validation.json 的 ias.kind 为 ready、身体及头盔编号、原版依赖、路由、双体型链数、脚尖方向。核对 mapping.json、ias_build_report.json 和 blender_build_ias.log 的未匹配骨骼。实际游戏表现需另外确认。
- 交付 validation.json 中 file 指向的完整包。model.zip、rig.hd2irpack.zip、converted.zip 是中间产物。保留 IAS 前置和物理解算 RC3.7.20 以上，停用同槽位冲突包。实测直接穿戴、幻化、第一人称遮挡、走向、足底、持枪、头发与明暗环境。

## 公开归档

本副本使用公开的特莉波卡 v8 成品作为材质参考。独立安装技能时将 IAS_BASE_PACKAGE 设为该 ZIP 的绝对路径。通用转换仍需外部 MHW_IAS_HOME 工具归档，包括 Worker、Blender、插件、模板和原版索引。公开仓库不含整套工具环境。特莉波卡 v8 的专用修正见对应工程的 scripts/contact.py、fit.py、blender_v10.py 和 blender_build_ias.py，通用生成器不会自动加入这些单模型修改。
