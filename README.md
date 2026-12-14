# Gamepad Calibrator

A single-file gamepad tester that **learns** your controller's layout instead of assuming it.
No build step, no dependencies, no network requests. Just open the HTML file.

**[▶ 在线试用](https://honshu123.github.io/gamepad-calibrator/)** ·
**[演示模式（不接手柄也能看）](https://honshu123.github.io/gamepad-calibrator/?demo=1)**

推荐 Chrome / Edge。Safari 对 Gamepad API 支持较晚，Firefox 的轴映射也可能不同，验收请用 Chrome。

Built because every existing web gamepad tester breaks on DInput-style controllers —
the d-pad arrives as one axis with eight discrete values, both triggers share a single axis,
and the right stick is not on axes 2/3. This one asks you to press each input once, then renders
whatever it actually found.

![Main view](docs/screenshot-main.png)

![Calibration wizard](docs/screenshot-calibrate.png)

> The UI is in Chinese. Everything else is plain JS in one file, easy to translate.

---

## 一个不猜键位的手柄测试页

单文件 HTML，无依赖、无构建、**不发任何网络请求**。因为大多数网页手柄测试站都假设手柄走标准映射，
遇到 DInput 描述符的手柄当场失效——十字键不是四个按钮而是一根轴的八个档位、两个扳机共用一根轴、
右摇杆竖轴不在第 4 号。这一版不猜：让你按一遍，它记住，再按记住的画。

### 能做什么

- 手柄名、vendor/product、按键数、轴数、`mapping` 是否为空
- 按键 / 摇杆 / 扳机 / 十字键实时高亮，摇杆显示幅度与角度
- 扳机显示行程百分比（按 rest→peak 归一，不依赖轴是 0~1 还是 -1~1）
- 浏览器轮询频率估算（**不是**手柄回报率，见下）
- 原始按键、原始轴网格，带实时数值
- 19 步自校准向导：按键、扳机、十字键四个方向、两个摇杆各两个方向、全部松开采零点
- 标定结果存 `localStorage`，键为 `vendor:product:name`，换手柄各自独立
- `?demo=1` 演示模式：没接手柄也能看到界面在动

### 做不到什么（重要）

写清楚，免得被误解：

- **背键、额外按键、宏、屏幕、灯效** —— 走厂商私有 HID 报告，浏览器 Gamepad API 不暴露。要读得用 WebHID 逆向报告格式，本项目不做。
- **真实回报率** —— 浏览器按自己的节奏轮询（通常 60Hz 或跟随屏幕刷新），你看到的是轮询频率，不是手柄的 1000Hz。想测真回报率得上 WebHID 或原生程序。
- **震动** —— 本页没接 `vibrationActuator`。
- **蓝牙延迟、断连质量** —— 浏览器不给这些数据。

### 怎么用

1. 手柄先连上（蓝牙或 USB），**按任意键**唤醒——Gamepad API 要有用户手势才认设备。
2. 打开 `index.html`。顶部出现手柄名就说明认到了。
3. 点右上「标定键位」，跟着 19 步走。每步只按一个输入，推摇杆要推到底停一下。
4. 标完按几下验收。某一步误绑了，点「重试这一步」；彻底不对劲，点「还原标准」重来。
5. 想确认绑到了哪根轴，点「导出诊断」，会吐出设备 id、键轴数、零点、当前值和每一步的 trace。

### 校准为什么这么做

普通测试页的失败点，逐个对：

| 现象 | 常见做法 | 这里怎么做 |
|---|---|---|
| 十字键四个方向按了没反应 | 只在 `buttons` 里找 | 也认轴；四个方向按**轴值**区分 |
| 十字键四个方向一起亮 | 记「轴 + 方向 + 阈值」 | 记精确值，±0.1 容差（半档是 0.143，不会串档） |
| LT 正常、RT 死掉 | 一根轴只绑一个键 | 扳机允许共用轴，靠正负方向分左右 |
| 右摇杆只有左右能动 | 写死 `axes[2]/axes[3]` | 摇杆也进标定，推一遍认轴号与方向 |
| 反向轴推上变下 | 不管 | 记 `sign`，渲染时翻转 |

### 参考的真机数据

开发时唯一实测过的设备是 **飞智 Vader 5S Pro**（Vendor `0x37d7` / Product `0x2816`，`mapping` 为空）：

- 15 个按键，11 根轴
- 十字键 = **轴 9 一根轴**，中心 `-1.2857`，八个方向是 `(v-4.5)/3.5` 的八档：

  | 方向 | ↑ | ↗ | → | ↘ | ↓ | ↙ | ← | ↖ |
  |---|---|---|---|---|---|---|---|---|
  | 轴 9 | −1.000 | −0.714 | −0.429 | −0.143 | +0.143 | +0.429 | +0.714 | +1.000 |

- LT = 轴 8，RT = 轴 10，各自独立，静止 −1、踩满 +1

这份数据是这套标定逻辑的由来。**其他设备我没实测过**，所以才做成标定而不是硬编码。

### 回归测试

`test/` 下有一个假手柄驱动的回归脚本：它按上面的真机布局造一个假 `Gamepad` 对象，
注入页面，用 headless Chrome 把 19 步标定全跑一遍，再逐个给输入、读回 SVG 状态。

```bash
pip install websocket-client
python3 test/make_fake_pad_page.py      # 生成 test/_test_calib.html
python3 test/run_regression.py 26       # 跑，等 26 秒
```

需要本机有 Chrome（脚本会自己找路径，也可用 `CHROME=` 环境变量指定）。
输出是标定结果 JSON 加一行行渲染状态，用来确认「四个方向各亮各的、斜按不误亮、扳机 0→1」。

### 欢迎报设备

这个项目最有价值的部分不是代码，是**设备覆盖**。我手上只有一把手柄。

如果你用着别的手柄，跑一遍标定，点「导出诊断」把结果贴到 Issue 里——尤其是哪一步卡住、
卡在哪根轴、什么值。这些数据能直接变成新的回归用例。

### 许可

MIT，见 `LICENSE`。代码没有第三方依赖，`test/` 里的假手柄数据来自作者自己的设备实测。
