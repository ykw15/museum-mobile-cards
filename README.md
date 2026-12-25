# 博物馆说明卡移动端页面

本仓库保存博物馆说明卡的可离线打开源文件、图片优化构建脚本和 GitHub Pages 部署配置。

## 源文件

- `博物馆说明卡汇总入口.html`：构建脚本读取的汇总入口源文件。
- `liaoning-museum-prompt-rework-20261225.html`：辽宁省博物馆返工版自包含源文件。
- `沈阳博物馆_手机端展览文物说明卡_20261225-prompt-rework.html`：沈阳博物馆返工版自包含源文件。
- `沈阳故宫博物院_多点位文物说明卡_交互版-prompt-rework.html`：沈阳故宫返工版自包含源文件。
- `朝阳博物馆_手机端展览文物说明卡_20261225-prompt-rework-20261225.html`：朝阳博物馆返工版自包含源文件。
- `朝阳北塔博物馆_手机端展览文物说明卡_20261225.html`：朝阳北塔博物馆自包含源文件。

源 HTML 中的文物图片以 base64 内嵌，可直接离线打开。

## 构建

```bash
python3 -m pip install pillow
python3 build_site.py
```

脚本会把内嵌图片抽取到 `site/assets/<page_key>/<hash>.webp`，并生成：

- `site/index.html`
- `site/liaoning-museum.html`
- `site/chaoyang-museum.html`
- `site/beita-museum.html`
- `site/shenyang-museum.html`
- `site/shenyang-palace.html`

GitHub Actions 在 `main` 分支更新后执行同一构建流程并部署 `site/` 到 GitHub Pages，不依赖临时 CDN 下载地址或 jsDelivr。
