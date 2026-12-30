# FreshProxyPool

FreshProxyPool 是一个免费代理 IP 池：从公开代理列表抓取候选代理，按目标网站验证，把可用代理写入 MongoDB，并通过 HTTP API 提供查询。

本项目基于 [xiaosimao/IP_POOL](https://github.com/xiaosimao/IP_POOL)（Apache License 2.0）修改而来。原项目依赖的爬虫框架已替换为本仓库自行编写的 `engine/` 模块。许可见 [LICENSE](LICENSE) 和 [NOTICE](NOTICE)。

## 功能

- 通过配置启用或停用代理来源，支持文本列表、JSON、XPath 和正则解析
- 并发验证代理是否能访问目标网站
- 只保存验证成功的代理
- Flask API：数量、随机一个、全部、删除
- 定期重新检测过期代理，失效则删除，仍可用则更新时间
- `service.py` 管理 MongoDB、API 和每小时调度

## 环境要求

- Python 3.9 或更高版本
- MongoDB（本机或可访问的实例）

## 快速开始

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 安装并启动 MongoDB

如果系统已经安装 MongoDB，并且监听 `127.0.0.1:27017`，可以跳过安装。

也可以下载官方二进制包，解压到项目目录，例如：

```bash
# 按系统和架构选择对应的 MongoDB 7.x 包
tar -xzf mongodb-linux-x86_64-*.tgz
mv mongodb-linux-x86_64-* mongodb
export MONGOD_BIN="$PWD/mongodb/bin/mongod"
```

`service.py` 查找 `mongod` 的顺序：

1. 环境变量 `MONGOD_BIN`
2. `PATH` 中的 `mongod`
3. 项目内的 `mongodb/bin/mongod` 或 `mongodb7/bin/mongod`

数据目录默认为项目下的 `mongo-data/`，可用 `MONGO_DATA_DIR` 修改。

### 启动服务

```bash
python service.py start
python service.py status
python service.py crawl
```

每小时自动抓取并清理过期代理：

```bash
python service.py start-scheduler
```

调度器启动后先等待一个周期，再开始第一次运行。可用 `SCHEDULER_INTERVAL` 修改间隔秒数，或设置 `SCHEDULER_RUN_IMMEDIATELY=1` 让它立即执行一次。

停止：

```bash
python service.py stop
```

也可以分别运行：

```bash
python crawler.py
python proxy_api.py
python delete_not_update_ip.py
```

## 配置

默认值如下，均可通过环境变量覆盖：

| 变量 | 默认值 | 说明 |
|---|---|---|
| `MONGO_HOST` | `127.0.0.1` | MongoDB 地址 |
| `MONGO_PORT` | `27017` | MongoDB 端口 |
| `MONGO_DB` | `free_ip` | 数据库名 |
| `API_HOST` | `127.0.0.1` | API 监听地址 |
| `API_PORT` | `22555` | API 端口 |
| `MONGOD_BIN` | 空 | mongod 可执行文件路径 |
| `THREAD_NUM` | `100` | 验证并发数 |
| `MONGO_DATA_DIR` | `./mongo-data` | 由 service.py 启动的 MongoDB 数据目录 |

集合名是 `proxy`。验证目标在 `proxy_basic_config.py` 的 `target_urls` 中，默认为 `https://www.baidu.com` 和 `https://httpbin.org/get`。

代理来源也在 `proxy_basic_config.py`。`status` 为 `active` 的来源会被抓取。原来的来源中有 4 个保留为 `inactive`，需要时改回 `active` 即可。

## API

默认地址：`http://127.0.0.1:22555`

| 路径 | 说明 |
|---|---|
| `/` | 接口列表 |
| `/count/` | 当前记录数 |
| `/get_one/` | 随机返回一个代理；池为空时返回 404 |
| `/get_all/` | 返回全部代理 |
| `/delete/?ip=127.0.0.1:8080&target_url=https://www.baidu.com` | 删除指定代理和目标网站对应的记录 |

```bash
curl http://127.0.0.1:22555/count/
curl http://127.0.0.1:22555/get_one/
curl http://127.0.0.1:22555/get_all/
```

## 当前启用的代理源

以下结果来自 2026-12-30 在一台测试机器上的抽样检测。每个来源最多抽取 200 个代理，分别请求 HTTP httpbin、HTTPS httpbin 和百度；任一目标成功即计为可用。免费代理变化很快，实际结果会随时间变化。

| 来源 | 地址 | 更新情况 | 候选数 | 抽样 | 可用 | 可用率 |
|---|---|---|---:|---:|---:|---:|
| monosans | https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/http.txt | 每小时 | 1489 | 200 | 37 | 18.5% |
| TheSpeedX | https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt | 不定期 | 2797 | 200 | 39 | 19.5% |
| proxifly | https://raw.githubusercontent.com/proxifly/free-proxy-list/main/proxies/protocols/http/data.txt | 约每 5 分钟 | 5691 | 200 | 23 | 11.5% |
| mmpx12 | https://raw.githubusercontent.com/mmpx12/proxy-list/master/http.txt | 当日有更新 | 130 | 130 | 7 | 5.4% |
| roosterkid | https://raw.githubusercontent.com/roosterkid/openproxylist/main/HTTPS_RAW.txt | 高频检查 | 150 | 150 | 41 | 27.3% |
| ProxyScrape 仓库 | https://raw.githubusercontent.com/proxyscrape/free-proxy-list/main/proxies/protocols/http/data.txt | 约每 5 分钟 | 1128 | 200 | 75 | 37.5% |
| maximilianfeix | https://raw.githubusercontent.com/maximilianfeix/free-proxy-list/main/http.txt | 每小时 | 182 | 182 | 96 | 52.7% |
| ProxyScrape API | https://api.proxyscrape.com/v2/?request=displayproxies&protocol=http&timeout=10000&country=all&ssl=all&anonymity=all | 在线 API | 860 | 200 | 66 | 33.0% |
| GeoNode | https://proxylist.geonode.com/api/proxy-list?limit=500&page=1&sort_by=lastChecked&sort_type=desc&protocols=http%2Chttps | 在线 API | 500 | 200 | 21 | 10.5% |

每个文本来源每次最多取 200 个候选代理，并在来源之间去重。

## 测试

本地集成测试会启动临时 HTTP 服务和临时代理，使用独立数据库 `freshproxypool_localtest` 和端口 `22556`，结束后删除测试数据库：

```bash
python tests/local_integration_test.py
```

## 安全提示

免费公共代理由未知第三方运营，可能记录、篡改或注入内容。不要通过它们发送密码、Cookie、令牌或其他敏感数据。明文 HTTP 尤其不安全。这些代理失效很快，需要定期重新抓取和检测。

## 许可证

本项目沿用 Apache License 2.0。原始项目为 [xiaosimao/IP_POOL](https://github.com/xiaosimao/IP_POOL)。修改说明见 [NOTICE](NOTICE)。
