# DEX-X

用于 X 的独立 DexKit 解析报告生成工具。在 Android Linux / ARM64（Minis、兼容环境）中手动执行，不使用 GitHub Actions。

## 设计

- `worker/` 保存报告生成专属 Kotlin 组件，不把桌面测试链放回 X 主仓库。
- `generate.py` 从指定 X 源码创建忽略的 `.local/X-private/` 隔离副本，并使用该源码的真实解析规则和方法哈希。
- X 源码、微信 APK、JNI 库、原始异常日志只保存在本机，不进入 Git 仓库。
- `reports/` 是本机产物，默认忽略；公开发布只允许通过校验的 JSON。
- 生成不等于适配。规则无法解析对应微信时，失败报告不能发布；也不代表微信内运行已验证。

## 环境

Python 3、Git、ripgrep、JDK 21、CMake、Ninja、ARM64 C/C++ 编译器，以及 X 所需的 Android SDK/NDK 和 Gradle。当前生成入口针对 Minis Alpine ARM64 工具链验证，不保证未经配置可在其它环境运行。

```sh
sh build-native.sh
python3 generate.py --x-source /path/to/X --apk /path/to/wechat.apk --native-library "$PWD/.local/native/libdexkit.so"
```

可选 `--features ExactFeatureClass` 仅用于定位，不应将不完整报告冒充完整支持。`--ndk-version`、`JAVA_HOME`、`ANDROID_HOME` 可指定工具链。生成使用本地 X 当前工作树；发布要求 X 工作树干净并已提交。

`reports/wechat-<versionName>-<versionCode>-domestic.json` 或 `google-play.json` 为清理本机路径后的报告。原始报告与生成日志位于 `.local/`。

## 手动发布

先检查报告：

```sh
python3 publish.py reports/wechat-版本-内部版本-domestic.json
```

确认要公开后，另行执行：

```sh
python3 publish.py reports/wechat-版本-内部版本-domestic.json --publish
```

使用本机 gh 已认证账号；不在代码、APK 或文档中存 Token。报告上传到本仓库 `Dex-Test` Release，已存在同名资产不会覆盖。不要提交或发布微信 APK、个人日志、数据库或私密 X 源码。

消费地址为 `https://github.com/WANG-JIAN-MING/DEX-X/releases/download/Dex-Test/<文件名>`。在首份有效报告发布前，X 应继续使用原来的下载地址，不能提前切换到空仓库。

## 来源

见 SOURCE.md 与 LICENSE。原始工作进程来自 X / WeKit，GPL-3.0；DexKit 是独立第三方项目。
