# Task Plan — 桌面宠物视觉升级 (iter/004)

**分支**: iter/004-visual-upgrade  
**创建**: 2026-05-20  
**状态**: in_progress

## 目标

提升动画流畅度 + 皮肤精细度。纯 QPainter 重绘，无外部依赖。

## 阶段

### Phase 1: 皮肤帧数升级 (assets_generator.py)
- [x] 1.1 重写 _draw_humanoid — 8/6/4/4 帧穿搭少年
- [x] 1.2 重写 _draw_cat — 8/6/4/4 帧毛茸茸猫
- [x] 1.3 新增 _draw_dog — 8/6/4/4 帧柴犬
- [x] 1.4 新增 _draw_sunflower — 8/6/4/4 帧向日葵
- [x] 1.5 更新 PRESETS 字典 + 重新生成所有皮肤 PNG

### Phase 2: 动画引擎升级 (pet_engine.py)
- [x] 2.1 FRAME_COUNTS 改为 8/6/4/4
- [x] 2.2 新增呼吸微动 (_breath_phase + render 缩放)
- [x] 2.3 新增随机眨眼 (_blink_timer + 闭眼帧覆盖)
- [x] 2.4 新增状态过渡 (cross-fade 0.2s)

### Phase 3: 移动缓动 (main.py)
- [x] 3.1 _update_roam 线性 → easeInOutQuad

### Phase 4: 集成收尾
- [x] 4.1 tray_manager 皮肤列表加入 dog/sunflower
- [x] 4.2 dialogue_data 为新皮肤补台词
- [x] 4.3 全量运行测试

## 错误记录

| 错误 | 尝试 | 解决 |
|------|------|------|
| - | - | - |
