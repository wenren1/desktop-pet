# Commercial Compliance Checklist — Desktop Pet

## 1. 自身代码许可

| 项目 | 状态 |
|------|------|
| 所有 .py 文件使用 MIT 许可证 | ✅ |
| 每个文件头部标注 `MIT License` | ✅ |
| 代码完全自写，无第三方代码复制 | ✅ |

## 2. 依赖库许可证审计

| 依赖 | 版本要求 | 许可证 | GPL 污染风险 | 商用结论 |
|------|----------|--------|-------------|----------|
| PySide6 | >=6.5.0 | LGPL v3 | 无（动态链接，LGPL 允许商用闭源） | ✅ 可商用 |
| pystray | >=0.19.5 | BSD | 无 | ✅ 可商用 |
| Pillow | >=10.0.0 | Historical Permission Notice (MIT-like) | 无 | ✅ 可商用 |
| pywin32 | >=306 | PSF (Python Software Foundation) | 无 | ✅ 可商用 |
| Python 3.14 | - | PSF | 无 | ✅ 可商用 |

**关键约束**:
- **PySide6 (LGPL)**: 必须以动态链接方式使用（pip 安装 .whl 即为动态链接），不得将 PySide6 代码静态编译入产物。用户可自行替换 PySide6 版本。
- PyInstaller 打包时 `--onedir` 模式天然保持 LGPL 动态链接合规要求。

## 3. 素材资源

| 资源 | 来源 | 许可 | 说明 |
|------|------|------|------|
| 皮肤精灵表 (cat/ghost/pig/default) | **自生成** (assets_generator.py) | MIT | QPainter 程序化绘制，无外部素材 |
| 托盘图标 | **自生成** (_make_icon_image) | MIT | PIL 程序化绘制 |

✅ **零外部素材依赖，100% 自生成。**

## 4. PyInstaller 打包合规

```
pyinstaller --onedir --windowed --name DesktopPet main.py
```

- `--onedir`: 保持 LGPL 动态链接合规
- `--windowed`: 无控制台窗口
- 皮肤文件夹 `skins/` 需随 exe 分发或作为外部目录加载
- 皮肤外部化：代码已支持 `skins/` 目录结构，用户在 exe 同级目录创建 `skins/<name>/*.png` 即可自定义

## 5. 分发前检查清单

- [ ] 确认 PySide6 以动态链接方式分发
- [ ] 分发包中包含 `requirements.txt` 或使用 PyInstaller `--onedir`
- [ ] 不在代码中包含任何 GPL/AGPL 许可的代码片段
- [ ] 自生成皮肤素材确保无版权问题
- [ ] 如使用 AI 生成皮肤，确认所用模型的输出许可条款
- [ ] 软件名称不与 "Qt" / "PySide" 商标冲突
- [ ] 分发时附带 LICENSE 文件（MIT）

## 6. 无需做的事

- ❌ 无需购买 Qt 商业许可（LGPL 动态链接免费商用）
- ❌ 无需购买 pystray 许可（BSD）
- ❌ 无需购买 Pillow 许可（HPND）
- ❌ 无需标注 "Powered by Qt"（LGPL 不要求）

## 审查日期

2026-05-19 — 通过。可商用分发。
