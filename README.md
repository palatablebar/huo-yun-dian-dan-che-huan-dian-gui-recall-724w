> 本地环境准备见 [RUNNING.md](RUNNING.md)。当前执行环境不提供 Docker，不要先尝试 `docker compose`。

# 货运电单车换电柜召回

配送调度按路线、合作网关和现行柜机状态核验可换电位置。工程接收配送途中待换电的货运车与计划路线，生成可到达且能交换对应电池的备选柜指引。

## 启动与演示

```sh
docker compose up -d --build --wait
docker compose exec -T app python -m swapdock.cli demo
docker compose exec -T app python -m pytest -q
```

`demo` 顺序展示当前结果、发布变更、更新后的结果、撤销后的恢复以及脏数据退化。演示使用临时库，服务数据留在 Compose 卷。`docker compose down` 后可再次启动并查询已有回执。

## 查询及版本操作

```sh
curl -sS http://127.0.0.1:18428/health
curl -sS http://127.0.0.1:18428/api/find-swap -H 'Content-Type: application/json' --data-binary @sample_data/request.json
curl -sS http://127.0.0.1:18428/api/find-swap -H 'Content-Type: application/json' --data-binary @sample_data/relay.json
curl -sS http://127.0.0.1:18428/api/plans/order-0048
docker compose exec -T app python -m swapdock.cli find-swap --input sample_data/degraded.json
docker compose exec -T app python -m swapdock.cli history battery_profiles
```

带 `trip_km` 的查询（如 `sample_data/relay.json`，配送单剩余四十八公里、车上续航六公里）会在回执的 `relay` 块给出全程接续方案：逐段列出换电柜与换完还能跑多远。任何一段接不上时方案为 `incomplete`，不算完成。方案按 `order` 持久化，同一单重跑不重复追加柜；上游数据更新后已发出的方案失效，`GET /api/plans/{order}` 或 `plan <订单号>` 可查看 `valid`/`invalidated`。字段与规划约定见 [docs/SPEC.md](docs/SPEC.md)。

API 规格在 `/openapi.json`，交互文档在 `/docs`。版本发布和撤销文件位于 `sample_data/`，通过 `publish battery_profiles sample_data/publish.json` 或 `rollback battery_profiles sample_data/rollback.json` 提交。演示文件是固定日期的业务回放，查询换版后的情况要把请求的 `at` 改为相应生效时点。`review battery_profiles sample_data/publish.json` 可在发布前查看实际变更行、隔离记录，以及每个属性的前后分布。`receipt <标识>` 按标识回查审计回执。

服务默认绑定到本机。接入共享环境时由调用方提供身份认证，并限制发布、撤销和回执读取权限。

`POST /api/channels/{channel}/browse` 可按当前有效版本、时间和字段检查来源记录。文本与布尔输入直接按字段名精确检索，数值和时间使用 `_minimum` 或 `_maximum`，列表用 `_has`。可配合 `limit`、`offset` 或上一页返回的 `next_after_id`。该接口面向维护者。

[字段与版本约定](docs/SPEC.md)
