# IM WS 自动化测试框架

## 目录结构

- `im_test_framework/clients`: WS 客户端实现（登录、心跳、发消息、收ACK/下发）
- `im_test_framework/protocol`: 协议封包/解包与命令字常量
- `im_test_framework/scenarios`: 场景编排（批量发送、消息丢失专项）
- `im_test_framework/reporting`: Allure 报告附件
- `im_test_framework/tests`: Pytest 用例（group/channel/private）
- `locustfile.py`: 压测入口
- `im_test_framework/artifacts`: 测试产物输出目录（自动创建）

## 安装依赖

```bash
./.venv/bin/pip install -r requirements-test.txt
```

## 运行 Pytest（群聊消息丢失专项）

```bash
./.venv/bin/pytest im_test_framework/tests/group \
  --ws-url "ws://im-websocket.ramon2025.com:1805" \
  --group-id 你的group_id \
  --sender-user-id 发送者user_id \
  --sender-token "发送者token" \
  --receiver-user-id 接收者user_id \
  --receiver-token "接收者token" \
  --batch-count 200 \
  --batch-interval-ms 50 \
  --ack-wait-seconds 60 \
  --deliver-wait-seconds 120 \
  --content-prefix "群丢失专项" \
  --content-format bmessage \
  --encrypt 0 \
  --alluredir im_test_framework/artifacts/allure-results
```

## 一键运行用例（推荐）

```bash
./.venv/bin/python im_test_framework/run_all_test_suite.py \
  --tests-path tests
```

也可以把这些前置参数放到：
- `im_test_framework/data/runtime_profile.json`

然后直接执行（无需每次手输账号和token）：

```bash
./.venv/bin/python im_test_framework/run_all_test_suite.py --tests-path tests/group
```

前置文件模板：
- `im_test_framework/data/runtime_profile.json.example`

或者用 shell 入口：

```bash
./im_test_framework/scripts/run_group_test_suite.sh \
  你的group_id 发送者user_id "发送者token" 接收者user_id "接收者token"
```

执行完成后会自动：
- 逐条用例执行
- 生成 Allure Results（按 run_id 分目录）
- 自动 `allure generate` 出 HTML 报告
- 输出汇总 JSON 与每个 case 的日志
- 输出“领导摘要页”Markdown（总用例数/通过率/失败TopN/最终结论）

## 查看 Allure 报告

```bash
allure serve im_test_framework/artifacts/allure-results
```

## 运行 Locust（可选）

```bash
export LOCUST_WS_URL="ws://im-websocket.ramon2025.com:1805"
export LOCUST_GROUP_ID="你的group_id"
export LOCUST_USER_ID="发送者user_id"
export LOCUST_TOKEN="发送者token"

./.venv/bin/locust -f locustfile.py
```

## 当前断言策略

- `test_group_batch_loss_core`: 断言群ACK无丢失（0x2002）
- `test_group_batch_deliver_with_observer`: 断言观察账号收到全部群下发（0x2004）

## 数据驱动（可选）

当前项目建议保留“轻量数据驱动”，理由：
- 你的核心工作是高频验证群消息稳定性，场景参数（批量数、间隔、等待时间）会频繁调整。
- 用 JSON 维护测试矩阵更高效，不需要反复改测试代码。

默认矩阵文件：
- `im_test_framework/data/group_case_matrix.json`

你只需要增删 case 或改参数，`run_all_test_suite.py` 即可按目标目录执行。

## 建议扩展

- 新增“刷新拉取窗口”场景：发送中断线重连后对比拉取缺口
- 新增媒体消息场景：图片/音频/视频 msgType 与素材前置校验
- 新增错误码回归：按命令字统一维护错误码判定表
