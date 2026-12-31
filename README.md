# Bemfa（巴法云）Home Assistant 集成

基于 [larry-wong/bemfa](https://github.com/larry-wong/bemfa) 修改，适配 **Home Assistant 2026 / Python 3.14**，并为同步配置流程增加了分类筛选与「自动化」独立分类。

## 本版改动

1. **HA 2026 兼容修复**
   - `manifest.json` 依赖改为 `paho-mqtt==2.1.0`
   - `const.py` 使用标准库 `enum.StrEnum`
   - `mqtt.py` 使用 `mqtt.Client(CallbackAPIVersion.VERSION1, uid, protocol=MQTTv311)`
   - `sync_sensor.py` 用 entity / device registry 替代已移除的 `area_entities`
   - `sync_light.py` 改用 Kelvin 色温属性，`sync_switch.py` 使用 `STATE_IDLE` / 字面量状态
2. **同步条目分类**
   - 新增 14 个分类：开关与设备、灯光、风扇、空调与温控、窗帘与卷帘、区域环境传感器、二元传感器、摄像头、门锁、媒体播放器、扫地机、场景、自动化、分组，另有「其他（未识别）」
   - 「自动化」实体从原先混杂的「开关与设备」中拆出，单独成类
   - 列表按分类顺序与名称排序，条目标签带 `[分类名]` 前缀
3. **配置界面改进**
   - 「同步实体 / 编辑同步 / 删除同步」三个入口均为**分类下拉 + 实体列表同页显示**
   - 切换分类后点击「下一步」即可刷新列表，无需退回菜单重选；同一流程内缓存候选数据
   - 未选条目时给出提示；补充中英文说明文案

原版三个操作保持不变：

| 操作 | 作用 |
| --- | --- |
| 同步实体 | 将 HA 中尚未同步的实体新建到巴法云并建立 MQTT 双向同步 |
| 编辑同步 | 对已同步条目改名或调整同步参数 |
| 删除同步 | 批量删除已同步条目及巴法云残留 topic |

## 安装

1. 将本仓库的 `custom_components/bemfa` 目录复制到 Home Assistant 配置目录下的 `custom_components/`：
   ```
   /config/custom_components/bemfa/
   ```
2. 重启 Home Assistant。
3. 在「设置 → 设备与服务 → 添加集成」中搜索 **Bemfa**，填写巴法云 UID 完成配置。
4. 在集成的「配置」中即可使用「同步实体 / 编辑同步 / 删除同步」。

## 许可证

MIT，见 [LICENSE](LICENSE)。上游版权归 larry-wong 所有。
