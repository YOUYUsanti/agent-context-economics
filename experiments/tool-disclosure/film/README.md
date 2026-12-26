# 一个工具都没删，Token 省了近一半

36 秒，1080 × 1920，30 fps。画面文字随镜头出现。[独立字幕](../clip.zh-CN.srt)用于上传为可开关的字幕轨。所有对白式文字均为视觉文案，无真人发言。

[八格分镜](preview.png) · [封面](cover.png) · [源文件](make.cjs)

制作环境为 Node.js、@napi-rs/canvas 1.2.1 和带 libx264 的 FFmpeg。提前准备好依赖，在当前目录运行下列命令。第一条重绘封面和预览，第二条另渲染 1,080 帧，写出无声的 picture.mp4。先备份要保留的同名文件。

```sh
node make.cjs
node make.cjs --render
```

默认字体为系统微软雅黑和 Arial。其他系统可在本目录放置有权使用的中文字体 local.ttf，并检查排版。字体没有随包提供。标题、条形图、文件夹、数字动画和彩纸在脚本里绘制。脚本内数字取自同一目录上层的 20 条观测。换数据需同步修改画面与字幕。

第 5 镜中，蓝条表示常驻组用量，绿条表示按需组用量，黄色部分是两组的差额。第 7 镜只统计必须查资料的三道题，各做两轮。片尾的平均用时差按全部 10 对计算。

双龙角色插画和部分绘制函数沿用 YOUYUsanti 的 [Astra Mood](https://github.com/YOUYUsanti/astra-mood) 和本系列前作，保留 [原 MIT 许可](LICENSE-astra-mood)。插画为 AI 辅助制作。发布版使用本系列前作的原创器乐重新剪辑。开源包仅含视觉源和字幕，不附音乐、字体或音频续作材料。

[下载短片、封面和独立字幕](https://github.com/YOUYUsanti/agent-context-economics/releases/tag/tool-disclosure-v2)。发布副本仅保留角色合图的图像数据，去掉了含标识符的附加元数据。像素内容未改动。作者署名、AI 辅助制作说明和原许可保留在本目录。
