# BOM30 石焚器 V6 · 龙玉引爆器

[煌黑龙 · 终结审判](../../武器/BOM30%20石焚器｜煌黑龙·终结审判%20V6%20龙玉引爆器.zip) · [冥赤龙 · 赤帝苍星](../../武器/BOM30%20石焚器｜冥赤龙·赤帝苍星%20V6%20龙玉引爆器.zip) · [SHA-256](../../SHA256SUMS)

![离线渲染，左为煌黑龙，右为冥赤龙](preview.png)

## 安装

1. 下载一款 ZIP，在 Echelon 或 HD2 Arsenal 中停用其他石焚器替换，然后导入完整 ZIP。无需 IAS。
2. 如使用 HD2 Clear Sight，将此包排在它下方，避免主爆炸被覆盖。
3. 要切换龙种，先停用已启用的石焚器包。两款共用同一套资源槽位。

若 Arsenal 导入过旧包且显示复制了 0 个文件，请先从模组库移除旧包，再导入新版。新版沿用原识别码，补丁直接放在 ZIP 根目录。单独部署时，Arsenal 应复制 9 个文件。

| 版本 | 引爆器 | 施法与引爆 |
| --- | --- | --- |
| 煌黑龙 · 终结审判 | 黑紫逆鳞、银爪、冰火龙玉 | 雷弧边界、落雷、火浪和冰蓝冲击波 |
| 冥赤龙 · 赤帝苍星 | 暗红鳞甲、金爪、白蓝星核 | 蓝焰边界、落星、星芒、焰墙和粉色余烬 |

待机时龙形内芯位于球中。启动后内芯收入底座，上空出现施法模型。半径约 40 米的边界仅作视觉提示，地形可能遮挡部分弧段。模组不调整伤害、判定或友伤。引爆音效使用对应的 MHW 技能音轨，冥赤龙主爆声按落星约 0.78 秒的时序编排。

遥控器保留原有食指扳机和拔销动作，结晶纹路常亮。预览使用离线灯光。已检查压缩包完整性、资源引用和模型数据，未进行游戏内验证。

## 工程

[制作脚本](scripts/)包含球壳与龙模型、雷界、苍星、音库映射、引爆特效、遥控器以及 Blender 预览。工程按阶段生成，最终只需安装 V6。

开发环境使用 Windows、Python 3.12、NumPy、DirectXTex 的 texconv、vgmstream-cli 和可选的 Blender 4.5。请将 scripts 中的文件复制到单独的构建目录，在该目录运行。成品安装无需这些开发工具。原始游戏资源、参考模组、工具运行时和构建缓存不随源码上传。

- 在 stock 中准备原版资源包 56a8b880459834b5 和 1bb8a056fc409587 及同名 .gpu_resources 文件。
- 在 reference 中放入本地的宝石心学院 Mea 石焚器 V7.7 全合一参考 ZIP，供读取格式模板。仅保留一份参考 ZIP。
- 在 src 中准备 em050.glb 和 em104.glb，在 src/rgba 准备对应的 RGBA DDS，在 src/thunder 准备雷击数据。src/audio 需要相应龙种的声音库、事件和特效触发表。文件名及本次构建输入摘要见 [inputs.sha256](inputs.sha256)。
- 将 texconv.exe 放入 tools，vgmstream-cli.exe 及依赖放入 tools/vgmstream。脚本匹配本次归档用的资源结构，游戏更新后需重新核对。
- 在空构建目录准备好输入后执行以下 PowerShell 命令。若要渲染预览，可在 release_jade.py 之前用 Blender 后台运行 jade_render.py。

~~~powershell
New-Item -ItemType Directory -Force -Path dist/V3,work/audio
python build.py --prepare
python thunder.py --prepare
python sapphire.py --prepare
python dragonjade.py --prepare
tools/texconv.exe -nologo -nogpu -bc q -y -f BC7_UNORM_SRGB -dx10 -o work/bc 'work/raw/*_S.dds'
tools/texconv.exe -nologo -nogpu -bc q -y -f BC7_UNORM_SRGB -dx10 -o work/bc 'work/raw/sapphire_*.dds'
tools/texconv.exe -nologo -nogpu -bc q -y -f BC7_UNORM -dx10 -o work/bc 'work/raw/*_L.dds'
python build.py
python thunder.py
python retract.py
python sapphire.py
python detonate.py
python dragonjade.py
python release_jade.py
~~~

最终 ZIP 位于 dist/V6。ZIP 时间戳与压缩设置可能影响重新构建的文件哈希，仓库根目录的 SHA256SUMS 对应本次发布的原件。
