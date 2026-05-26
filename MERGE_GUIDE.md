# 上游同步操作指南

## 角色分工

- **[你做]** = 你亲自操作（GitHub 网页、决策、确认）
- **[我做]** = 你跟我说一声，我用 git 命令帮你执行
- **[一起]** = 我执行，遇到选择时问你

---

## 一、初始化（只做一次）

### 1. [你做] 在 GitHub 网页 Fork 仓库

1. 打开 https://github.com/simonlin1212/TradingAgents-astock
2. 右上角点 **Fork** 按钮
3. 完成后会跳转到你的 fork 页面，地址形如 `https://github.com/你的用户名/TradingAgents-astock`
4. 把这个地址告诉我:https://github.com/fengyunzyl/zhixuanTradingAgents

### 2. [我做] 配置本地 git remote

我会执行：
- 把现在的 `origin`（指向别人的库）改名为 `upstream`
- 添加你的 fork 为新的 `origin`
- 验证配置

### 3. [我做] 保存你当前的私有改动

你现在工作区有 30 个文件没提交，我会：
- 创建 `my-mods` 分支
- 把所有未提交改动 commit 到 `my-mods`
- 打一个 `backup-初始化` tag 兜底，万一搞砸能秒回

### 4. [我做] 把当前状态推到你的 fork

- 推 `main` 分支到你的 fork
- 推 `my-mods` 分支到你的 fork

**做完这一步，初始化就完成了**，以后再不用做。

---

## 二、第一次合并上游已有的 14 个 commit

> 这次是特殊情况——上游已经领先你 14 个 commit，要一次合并进来。
> 以后上游每次更新只走"第三节"的流程就行。

### 5. [我做] 拉上游最新代码到 main

- `git fetch upstream`
- 切到 `main`，`git merge upstream/main`（必然无冲突，因为 main 干净）
- 推 `main` 到你的 fork

### 6. [一起] 把上游变更合并到 my-mods（**这步会出冲突**）

我执行 `git rebase main`，然后**逐个冲突**按之前给你的 A/B/C/D 分类处理：

| 分类 | 处理方式 | 例子 |
|---|---|---|
| **A 清理类** | 直接采纳上游 | README/CLAUDE.md 文案 |
| **B 推荐拿** | 上游 + 保留你的核心改动 | 模型选择器、合规免责声明 |
| **C 巨型变更** | **每个都问你** | akshare 移除（a_stock.py） |
| **D 你已做过** | 保留你的版本 | utils.py、tools 描述强化 |

每个冲突我会做的事：
1. 展示「上游怎么改的」vs「你怎么改的」
2. 给出推荐 + 理由
3. 你回复"按你的建议" / "用我的" / "我看看"
4. 我按你的指令处理，继续下一个冲突

### 7. [我做] 推 my-mods 到你的 fork

冲突全部解决后：
- `git push --force-with-lease origin my-mods`

---

## 三、以后每次上游更新（标准流程）

**你只需要跟我说一句话：「帮我同步上游」**

我会自动跑完整套流程：

1. fetch upstream，看上游有什么新 commit
2. 更新 main，推到你 fork
3. rebase my-mods on main
4. 有冲突时**逐个问你**
5. push my-mods 到你 fork
6. 最后给你一份「这次同步带进来了什么新功能」的清单

---

## 四、紧急回滚

如果合并过程出问题，跟我说一句：**「回滚到 backup tag」**

我会执行 `git reset --hard <最近的 backup tag>`，仓库恢复到同步前状态。

每次重大合并前，我都会先打 backup tag。

---

## 五、当前进度记录

| 项目 | 状态 |
|---|---|
| Fork 完成 | ✅ `https://github.com/fengyunzyl/zhixuanTradingAgents` |
| Remote 配置 | ✅ origin=fork, upstream=原仓库 |
| backup tag | ✅ `backup-init-20260526` |
| my-mods 分支创建 | ✅ |
| 推送到你的 fork | ✅ |
| 首次合并 14 个上游 commit | ✅ 2026-05-26 |
| 对齐到上游 commit | ✅ `2ba585a`（v0.2.7） |
| merge 完成 tag | ✅ `merged-upstream-v0.2.7-20260526` |
| 测试通过情况 | ✅ 107/107（`test_google_api_key` 因可选依赖跳过） |

### 这次合并做的决策记录

- **a_stock.py**: 整体取上游（路线 A）—— akshare 移除 + v0.2.7 失效接口替换
- **CLAUDE.md**: 整体取上游（更准确）
- **`.streamlit/config.toml`**: 合并两边（暗色主题 + 你的 browser/server 配置）
- **pyproject.toml**: 删除 akshare 依赖 + 取上游 `[google]` 可选依赖
- **research_manager.py / trader.py**: 保留你的（带显式中文免责声明）
- **interface.py**: 两边的 import 都保留
- **web/app.py**: 取上游（让 sidebar 模型选择器能工作）+ 默认值改为 deepseek-v4-pro
- **web/pdf_export.py**: 保留你的（你的实现更完整）

### 已知后续问题

- `langchain-google-genai` 现在是可选依赖，如需 Google 模型: `pip install -e ".[google]"`
- 如果以前依赖 `akshare`，重新安装后 a_stock.py 已全部走直连 HTTP，不再需要

## 关于 GitHub 认证（首次需要做一次）

首次 push 需要你在终端跑：
```bash
cd /Users/zhaiyalin/Desktop/MY/myself/newlianghua
git push -u origin my-mods
```
- Username: `fengyunzyl`
- Password: **Personal Access Token**（不是 GitHub 登录密码）
  - 没有的话去 https://github.com/settings/tokens 生成（勾 `repo` scope）

输一次 token 后 macOS keychain 会记住，以后我可以直接 push。

---

## 六、my-mods 分支包含的私有功能（绝对不能丢）

- **结构化输出 + Pydantic Schemas**（`tradingagents/agents/schemas.py`）
- **中文报告语言化**（schemas 中文 render + agent_utils 强化中文 prompt）
- **5 档评级模块**（`tradingagents/agents/utils/rating.py` 新文件）
- **测试套件**（test_memory_log / test_signal_processing / test_structured_agents）
- **DeepSeek-v4-pro 默认配置**（default_config.py + openai_client.py 黑名单）
- **暗色主题 CSS 扩展**（web/app.py 大段样式）
- **PDF 导出扩展**（web/pdf_export.py）
- **数据质量摘要字段**（trading_graph.py）
- **interface.py 自动 ticker 归一化路由**

合并冲突时我会重点保护这些。

---

## 七、第一次想开始？

跟我说：**「我 fork 好了，地址是 https://github.com/xxx/yyy」**

我就从步骤 2 开始执行。
