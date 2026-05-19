# 桌面宠物 (Desktop Pet)

基于 PySide6 的 Windows 桌面宠物应用。简约几何风格，支持多种皮肤、系统托盘、穿透模式。

## 功能

- 4 套皮肤：人形（默认）/ 小猫 / 幽灵 / 小猪
- 鼠标穿透模式（Ctrl 按下 3 秒临时关闭穿透，右下角 10×10 热区切换）
- 自动漫游：闲置后随机走动画移动到新位置
- 状态系统：心情 / 饱腹 / 饮水，随时间衰减
- 右键菜单：喂食、喝水、玩耍、改名、切换皮肤
- 系统托盘图标与控制菜单
- 开机自启（注册表 Run 键）
- 窗口位置 / 皮肤 / 名字 / 穿透模式自动保存

## 安装

```bash
pip install -r requirements.txt
```

或手动安装：

```bash
pip install PySide6>=6.5.0 pystray>=0.19.5 Pillow>=10.0.0 pywin32>=306
```

## 运行

```bash
cd pet_app
python main.py
```

## 皮肤 / 自定义

皮肤文件夹：`pet_app/skins/<skin_name>/`

每个皮肤需要 4 张精灵表 PNG（水平等分帧）：

| 文件 | 状态 | 帧数 |
|------|------|------|
| `idle.png` | 待机 | 4 |
| `walk.png` | 走路 | 4 |
| `click.png` | 点击 | 2 |
| `special.png` | 特殊 | 2 |

每帧宽高 128×128，精灵表宽度 = 128 × 帧数。

**生成预设皮肤：**

```bash
python assets_generator.py --all    # 生成全部
python assets_generator.py cat      # 仅生成小猫
```

**添加自定义皮肤：** 在 `skins/` 下创建新文件夹，放入 4 张精灵表即可。应用启动后可通过托盘菜单或右键菜单切换。

## PyInstaller 打包

```bash
pip install pyinstaller
pyinstaller --onedir --windowed --name DesktopPet main.py
```

打包后将 `skins/` 文件夹复制到 exe 同级目录。

### 打包选项

| 选项 | 说明 |
|------|------|
| `--onedir` | 保持 LGPL 动态链接合规（推荐） |
| `--onefile` | 单文件但启动慢，LGPL 合规需额外处理 |
| `--windowed` | 无控制台窗口 |
| `--add-data "skins;skins"` | 皮肤内嵌到 exe（`--onefile` 时使用） |

## 技术栈

| 组件 | 库 | 许可证 |
|------|-----|--------|
| GUI 渲染 | PySide6 (Qt) | LGPL v3 |
| 系统托盘 | pystray | BSD |
| 窗口管理 | ctypes (Windows API) | 系统 |
| 图标生成 | Pillow | HPND |
| 开机自启 | winreg | 系统 |

## 目录结构

```
pet_app/
├── main.py              # 入口
├── pet_engine.py        # 动画状态机与渲染
├── window_manager.py    # Windows 透明/置顶/穿透封装
├── tray_manager.py      # 系统托盘与菜单
├── config_manager.py    # JSON 配置与注册表
├── assets_generator.py  # 精灵表生成器
├── config.json          # 运行时自动生成
├── skins/
│   ├── default/         # 人形（4 张精灵表）
│   ├── cat/             # 小猫
│   ├── ghost/           # 幽灵
│   └── pig/             # 小猪
├── requirements.txt
├── README.md
├── COMMERCIAL_CHECKLIST.md
└── LICENSE
```

## 操作说明

| 操作 | 方式 |
|------|------|
| 拖拽宠物 | 按住 Ctrl（穿透关闭）后左键拖拽，或关闭穿透模式直接拖拽 |
| 右键菜单 | 右键点击宠物 |
| 穿透切换 | 托盘菜单 / 右键菜单 / Ctrl 临时切换 / 右下角热区 |
| 隐藏/显示 | 双击托盘图标 |

## 许可证

MIT License.
