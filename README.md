# TDDE 透皮报告技能市场

WorkBuddy 添加市场时填这个仓库。市场里只有一个套件：`tdde-permeation-report`。

## 本机尚未推到 GitHub 时

在「添加市场」里填本地目录：

```text
C:\Users\余剑\.workbuddy\plugins\marketplaces\tdde-permeation-marketplace
```

推到 GitHub 之后，改填 `owner/tdde-permeation-marketplace`。

## 更新后如何同步

1. 修改 `plugins/tdde-permeation-report` 里的技能文件。
2. 把这三处版本一起加一号：`.codebuddy-plugin/marketplace.json`、插件的 `.codebuddy-plugin/plugin.json`、`SKILL.md` 的 `version`。
3. 提交并推到 GitHub 的默认分支。
4. 在 WorkBuddy 的这个市场里点更新。市场源是 GitHub 且开启自动更新时，之后会按仓库最新提交同步。
