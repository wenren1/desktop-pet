# Findings — 桌面宠物视觉升级

## 代码分析 (2026-05-20)

### 当前动画系统
- pet_engine.py: FRAME_COUNTS = {idle:4, walk:4, click:2, special:2}
- 帧率 30fps → 每帧停留 7.5个渲染帧 → 卡顿感明显
- 移动: 线性插值 step = min(speed*dt, dist) → 匀速无缓动
- 状态切换: 无过渡，直接跳变

### 当前皮肤系统
- assets_generator.py: 4套 PRESETS (humanoid/cat/ghost/pig)
- 全部 QPainter 几何图元: 圆/矩形/线条/多边形
- 128×128 像素/帧，水平排列精灵表
- 无渐变/阴影/纹理，纯色填充为主

### AI 能力检测
- Ollama: qwen2.5:7b, deepseek-v4-pro, llama3.1 — 纯文本模型
- ComfyUI: 未安装
- diffusers/transformers: 未安装
→ 无法生成 PNG 精灵图，确认方案 A (纯 QPainter)
