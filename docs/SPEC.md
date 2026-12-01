# 货运电单车换电柜召回数据与决策约定

业务回执含 `find-swap` 的结果、各阶段来源版本及隔离计数。

## 请求与状态

查询由 `POST /api/find-swap` 或 CLI 的 `find-swap` 命令接收。请求示例位于 `sample_data/request.json`。`at` 是观察时刻，接受带时区 ISO 8601。省略时采用服务器 UTC 当前时间。

每个来源版本为不可变快照。`replace` 全量替换，`delta` 依据 `expected` 指定的上一版本应用记录级修改。`operation=remove` 仅用于增量发布。`effective` 指定生效时间，多次操作同一时点时按提交顺序。撤销将旧版本重新激活，旧的发布活动和回执仍可查询。

`starts`（含）和 `ends`（不含）在版本内部限制单条记录的可见区间。无效区间、错误类型和重复 ID 会隔离。未明确允许部分发布时，存在隔离行会终止整个发布。

请求在同一个 SQLite 读快照内选取所有生效版本。各阶段回执记录直接上游的指纹，指纹由渠道、发布流水、来源内容、上游和当次阶段结果计算。

## 来源与业务规则

| 来源 | 字段（必填，问号为可选） | 使用方式 |
|---|---|---|
| `route_corridor` | `route` text, `segment` text, `start_km` decimal, `stop_km` decimal, `toll` flag, `detour` decimal | 按里程方位、车辆剩余里程及路段额外距离确定可达搜索范围。 |
| `dock_nearby` | `dock` text, `segment` text, `spur` decimal, `stock` integer, `verified` flag | 按可达路段与实际出入口绕行距离召回自营柜，低里程优先。 |
| `partner_network` | `dock` text, `network` text, `segment` text, `offset` decimal, `rating` integer, `contract` flag | 按合作等级召回已允许的柜机，与距离序列做倒数秩融合。 |
| `battery_profiles` | `dock` text, `family` text, `slots` integer, `charge` integer, `voltage` integer | 核对电池世代和同柜有电数量，适配证据不足则不展示柜。 |
| `cabinet_shutdowns` | `dock` text, `operating` flag, `checked` instant | 仅使用时效内最新遥测，闭锁冲突、未来观测、过时观测全部保守处理。 |
| `swap_detour` | `dock` text, `entrance` text, `enabled` flag, `entrance_km` decimal | 用有效出入口说明生成指引，保留绕行距离和剩余电池证据。 |

## 输出

`status=served` 表示已完成裁决。业务空集仍返回一份回执。`result.items` 为按业务顺序选出的对象，`result.reasons` 逐项说明排除或降级。缺失生效版本时返回 `unavailable`，写入遇到过期的 `expected` 返回 HTTP 409。

样例中混入缺字段、空区间和同 ID 上下游冲突。查询使用干净的有效行，隔离内容可通过来源历史回查。

## 全程接续方案（relay）

请求携带 `trip_km`（配送单剩余里程）时进入全程接续规划，此时 `order`（配送单号）与 `pack_range_km`（满电兼容电池标称续航）为必填，建议固定 `at` 以便复核。搜索窗口由 `range_km` 扩大为 `trip_km`，沿途柜只要处在里程走廊内都会进入候选（`swap_detour.pool`，不受 `limit` 展示限额影响），首段是否在当前续航内、后续每段是否接得上由规划器逐段核验。

回执增加 `relay` 块：

- `segments` 逐段给出换电柜、入口、`ride_km`（本段骑行里程）、`range_after_km`（换完还能跑多远，按柜内最佳兼容电池电量折算）与 `position_km`。
- 规划按位置动态规划，目标依次是总绕行最小、换电次数最少；只取最近的柜可能接不上下一段，能接上的柜可能要多绕几公里，规划器会全局取舍。
- 任何一段接不上时 `status=incomplete`，方案不算完成：给出已能接续的分段和 `gap`（停滞里程、终点、缺口里程）。`status=complete` 时给出 `arrival`（末段里程与到达剩余续航）。
- `versions`/`fingerprint` 记录方案所依据的各来源版本与指纹。

方案按 `order` 持久化，同一单重跑结果一致时标记 `issued=reused`，不会重复追加柜；上游任一来源发布新版本后，已发出的方案即失效（`GET /api/plans/{order}` 或 CLI `plan <订单号>` 返回 `status=invalidated`），按新数据重跑同一单会以 `issued=replaced` 替换旧方案并记录 `superseded` 指纹。每单只保留最新一份方案。
