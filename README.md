# 农村公益岗位考勤与补贴管理系统

基于 Flask 与 Vue 3 的前后端分离系统，面向乡镇人社所与村级专干，覆盖公益岗位设置、人员档案、考勤打卡、请假审批、补贴核算与发放、统计报表与通知公告。

## 技术构成

| 层次 | 技术选型 |
|------|----------|
| 前端 | Vue 3.5、Vite 7、Vue Router 4、Pinia 3、Element Plus 2.14、Axios 1.12 |
| 后端 | Python 3.12、Flask 3.1.3、Flask SQLAlchemy 3.1.1、Flask JWT Extended 4.7.4、Flask CORS 6.0.5 |
| 数据库 | SQLite |

前后端通过 HTTP 接口交换 JSON 数据，接口统一以 `/api` 开头，使用 JWT 令牌鉴权。开发阶段由 Vite 代理转发请求，浏览器始终访问同一源。

## 目录结构

```
rural_attendance_system/
├── backend/
│   ├── app/
│   │   ├── __init__.py            应用工厂
│   │   ├── extensions.py          数据库与 JWT 实例
│   │   ├── models.py              十张表的模型定义
│   │   ├── security.py            令牌校验与角色装饰器
│   │   ├── blueprints/            认证 概览 岗位 人员 考勤 请假 补贴 公告 报表
│   │   └── services/              考勤判定与补贴核算
│   ├── config.py                  分环境配置
│   ├── seed.py                    演示数据生成
│   ├── run.py                     启动入口
│   ├── smoke_test.py              四十二个接口的冒烟测试
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/index.js           Axios 封装与令牌拦截
│   │   ├── router/index.js        路由表与访问守卫
│   │   ├── stores/user.js         Pinia 用户会话
│   │   ├── views/                 九个页面组件
│   │   └── styles/global.css
│   ├── vite.config.js
│   └── package.json
├── report_tools/                  报告配图与文档生成脚本
├── 启动系统.bat
└── README.md
```

## 运行方式

首次运行需要初始化数据库并写入演示数据。

```
cd backend
python run.py --init
```

之后开两个终端分别启动。

后端：

```
cd backend
python run.py
```

前端：

```
cd frontend
pnpm install
pnpm dev
```

浏览器打开 http://127.0.0.1:5173 即可。Windows 下可直接双击 `启动系统.bat`，脚本会完成上述两步。

若要在其他设备访问，后端改用 `python run.py --host 0.0.0.0`，前端改用 `pnpm dev --host 0.0.0.0`，再用本机的局域网地址访问。

## 演示账号

| 角色 | 账号 | 口令 |
|------|------|------|
| 乡镇管理员 | admin | admin123 |
| 村级专干 | supervisor1 | sup123 |
| 公益岗人员 | zhangsan | 123456 |

## 演示数据规模

三个行政村、六个公益岗位、八名在岗人员，近三个月的考勤记录四百九十五条，补贴记录二十四条，另有请假申请与通知公告若干。

## 主要业务规则

- 迟到：签到时间晚于岗位规定上班时间十分钟以上
- 早退：签退时间早于岗位规定下班时间十分钟以上
- 工时：签退时间减签到时间，按分钟取整，负数归零
- 补贴金额：出勤天数乘以岗位日补贴，不超过岗位月度封顶
- 计入补贴的状态为正常、迟到、早退，请假与缺勤不计
- 已审批或已发放的补贴在重新核算时不被覆盖

## 接口测试

```
cd backend
python smoke_test.py
```

覆盖认证、概览、岗位、人员、考勤、请假、补贴、报表、公告九类接口，共四十二个用例，包含越权访问与参数校验的负向测试。

## 报告文档

`report_tools` 下保存了配图与文档的生成脚本：

- `make_diagrams.py` 生成实体关系图、总体架构图、功能结构图，均为黑白线条
- `capture.py` 用无头浏览器登录系统后逐页截图
- `make_code_shots.py` 把源码渲染成带行号与语法着色的图片，并生成运行窗口截图
- `make_report.py` 两遍排版，先导出 PDF 取标题页码，再把页码写回目录
