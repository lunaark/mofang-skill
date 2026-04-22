# 组件模板（主题占位符版）

所有主题共用这份 HTML 模板，色值用 `{{key}}` 占位。生成 HTML 时把主题 YAML 里的 `palette` 展开替换即可。

## 占位符说明

| 占位符 | 含义 | 必填 |
|---|---|---|
| `{{primary}}` | 主色：章节编号、重点字、金句底色 | 是 |
| `{{accent}}` | 辅色：装饰线、边框、引用左边 | 是 |
| `{{bg_main}}` | 正文背景（米白/浅色） | 是 |
| `{{bg_outer}}` | 最外层边框色 | 是 |
| `{{text_main}}` | 正文字色 | 是 |
| `{{text_dark_bg}}` | 深色卡片上的文字 | 是 |
| `{{card_bg}}` | 浅色卡片/信息框 | 是 |
| `{{quote_bg}}` | 深色引言卡片背景 | 是 |
| `{{highlight_bg}}` | 高亮标记背景（通常 primary 半透明） | 是 |
| `{{divider}}` | 分割线颜色 | 是 |

## 整体结构

- 最外层 `<section>`：背景 `{{bg_outer}}`，padding 4px，border-radius 12px
- 内容区 `<section>`：背景 `{{bg_main}}`，border-radius 12px，padding 24px 12px，max-width 800px
- 首尾深色引言卡片贴边

## 组件清单

### 1. 章节标题（section_heading）

```html
<section style="margin: 36px 0 20px 0;">
  <section style="display: table; width: 100%;">
    <section style="display: table-cell; width: 40px; vertical-align: middle;">
      <span style="display: inline-block; width: 30px; height: 30px; background-color: {{primary}}; color: {{text_dark_bg}}; text-align: center; line-height: 30px; font-weight: bold; border-radius: 4px; font-size: 15px;">1</span>
    </section>
    <section style="display: table-cell; padding-left: 10px; vertical-align: middle;">
      <h2 style="font-size: 18px; color: {{text_main}}; margin: 0; font-weight: bold;">标题文字</h2>
    </section>
  </section>
  <section style="height: 2px; background: linear-gradient(to right, {{accent}} 0%, {{divider}} 60%, transparent 100%); margin-top: 12px;"></section>
</section>
```

编号从 1 开始递增。没有明确编号也要自动加。

### 2. 小节标题（subheading）

```html
<section style="margin: 24px 0 14px 0; border-left: 4px solid {{accent}}; padding-left: 12px;">
  <h3 style="font-size: 16px; color: {{primary}}; margin: 0; font-weight: bold;">小节标题</h3>
</section>
```

### 3. 正文段落（paragraph）

```html
<p style="font-size: 15px; color: {{text_main}}; line-height: 1.8; margin: 0 0 20px 0;">正文内容</p>
```

### 4. 重点强调（三种手法混用）

**高亮标记**（关键词）：
```html
<span style="background-color: {{highlight_bg}}; padding: 1px 4px;">关键词</span>
```

**加粗变色**（重要观点）：
```html
<strong style="color: {{primary}}; font-weight: 600;">重要观点</strong>
```

**下划线装饰**（结论语）：
```html
<span style="border-bottom: 2px solid {{accent}};">结论语句</span>
```

三种手法每篇都应出现。同段落不要叠加。

### 5. 引言/摘要卡片（intro_card）

```html
<section style="background-color: {{quote_bg}}; padding: 22px 18px; margin: 24px 0; border-radius: 6px;">
  <p style="font-size: 15px; color: {{text_dark_bg}}; line-height: 1.9; margin: 0;">
    引言内容，可包含 <strong style="color: {{accent}}; font-weight: 600;">辅色强调</strong> 文字。
  </p>
</section>
```

开头卡片 `margin: 0 0 24px 0`，结尾卡片 `margin: 30px 0 0 0`。

### 6. 引用框（blockquote）

```html
<section style="background-color: {{highlight_bg}}; border-left: 4px solid {{accent}}; padding: 16px 18px; margin: 20px 0; border-radius: 0 6px 6px 0;">
  <p style="font-size: 14px; color: {{text_main}}; line-height: 1.8; margin: 0;">引用内容</p>
</section>
```

### 7. 信息框/要点框（info_box）

```html
<section style="background-color: {{card_bg}}; padding: 18px; margin: 24px 0; border: 1px solid {{divider}}; border-radius: 6px;">
  <p style="font-size: 15px; color: {{primary}}; margin: 0 0 12px 0;">
    <strong>核心要点：</strong>
  </p>
  <p style="font-size: 14px; color: {{text_main}}; line-height: 1.8; margin: 0 0 10px 0;">
    1. 第一个要点，可以 <span style="background-color: {{highlight_bg}}; padding: 1px 4px;">高亮</span>。
  </p>
  <p style="font-size: 14px; color: {{text_main}}; line-height: 1.8; margin: 0;">
    2. 第二个要点。
  </p>
</section>
```

### 8. 对比双栏（two_column）

```html
<section style="display: table; width: 100%; border-spacing: 10px; margin: 24px 0;">
  <section style="display: table-cell; width: 48%; background-color: {{card_bg}}; padding: 16px; border-left: 4px solid {{primary}}; vertical-align: top; border-radius: 0 6px 6px 0;">
    <p style="font-size: 13px; color: {{primary}}; margin: 0 0 8px 0;"><strong>左栏标题</strong></p>
    <p style="font-size: 14px; color: {{text_main}}; line-height: 1.8; margin: 0;">左栏内容</p>
  </section>
  <section style="display: table-cell; width: 48%; background-color: {{card_bg}}; padding: 16px; border-left: 4px solid {{bg_outer}}; vertical-align: top; border-radius: 0 6px 6px 0;">
    <p style="font-size: 13px; color: {{bg_outer}}; margin: 0 0 8px 0;"><strong>右栏标题</strong></p>
    <p style="font-size: 14px; color: {{text_main}}; line-height: 1.8; margin: 0;">右栏内容</p>
  </section>
</section>
```

### 9. 步骤卡片（steps_card）

```html
<section style="background-color: {{card_bg}}; border: 1px solid {{divider}}; padding: 20px; margin: 24px 0; border-radius: 6px;">
  <section style="margin-bottom: 16px; padding-bottom: 16px; border-bottom: 1px solid {{divider}};">
    <p style="font-size: 13px; color: {{text_dark_bg}}; background-color: {{primary}}; display: inline-block; padding: 2px 10px; margin: 0 0 8px 0; border-radius: 3px;">第一步</p>
    <p style="font-size: 14px; color: {{text_main}}; line-height: 1.8; margin: 0;">步骤描述。</p>
  </section>
  <section style="margin-bottom: 16px; padding-bottom: 16px; border-bottom: 1px solid {{divider}};">
    <p style="font-size: 13px; color: {{text_dark_bg}}; background-color: {{primary}}; display: inline-block; padding: 2px 10px; margin: 0 0 8px 0; border-radius: 3px;">第二步</p>
    <p style="font-size: 14px; color: {{text_main}}; line-height: 1.8; margin: 0;">步骤描述。</p>
  </section>
  <section>
    <p style="font-size: 13px; color: {{text_dark_bg}}; background-color: {{primary}}; display: inline-block; padding: 2px 10px; margin: 0 0 8px 0; border-radius: 3px;">第三步</p>
    <p style="font-size: 14px; color: {{text_main}}; line-height: 1.8; margin: 0;">步骤描述。</p>
  </section>
</section>
```

### 10. 带编号列表（numbered_list）

```html
<section style="background-color: {{card_bg}}; padding: 16px 18px; border-radius: 6px; margin: 20px 0;">
  <p style="font-size: 14px; color: {{text_main}}; line-height: 1.8; margin: 0 0 8px 0;">
    <span style="color: {{primary}}; font-weight: bold;">1.</span> <strong style="color: {{text_main}}; font-weight: 600;">列表项标题</strong>
  </p>
  <p style="font-size: 14px; color: {{text_main}}; line-height: 1.8; margin: 0 0 14px 0; padding-left: 20px;">列表项描述。</p>
  <p style="font-size: 14px; color: {{text_main}}; line-height: 1.8; margin: 0 0 8px 0;">
    <span style="color: {{primary}}; font-weight: bold;">2.</span> <strong style="color: {{text_main}}; font-weight: 600;">列表项标题</strong>
  </p>
  <p style="font-size: 14px; color: {{text_main}}; line-height: 1.8; margin: 0; padding-left: 20px;">列表项描述。</p>
</section>
```

### 11. 左边框重点段落（accent_paragraph）

```html
<p style="font-size: 14px; color: {{text_main}}; line-height: 1.8; margin: 0 0 14px 0; padding-left: 16px; border-left: 3px solid {{accent}};">
  带左边框的重点段落。
</p>
```

### 12. 居中金句（centered_quote）

```html
<section style="background-color: {{primary}}; padding: 24px 18px; margin: 30px 0; border-radius: 6px; text-align: center;">
  <p style="font-size: 16px; color: {{text_dark_bg}}; line-height: 1.8; margin: 0; letter-spacing: 1px;">
    <strong>金句或结语</strong>
  </p>
</section>
```

### 13. 分割线（divider）

```html
<section style="border-top: 2px dashed {{divider}}; margin: 28px 0;"></section>
```

### 14. 无序列表（bullet_list）

```html
<section style="margin: 16px 0;">
  <p style="font-size: 14px; color: {{text_main}}; line-height: 1.8; margin: 0 0 10px 0; padding-left: 18px;">
    <span style="display: inline-block; width: 8px; height: 8px; border: 2px solid {{primary}}; border-radius: 50%; margin-right: 8px; vertical-align: middle;"></span>列表项内容
  </p>
</section>
```

## 图片规范

### GIF 动图
```html
<p style="text-align: center; margin: 24px 0;">
  <img src="..." alt="..." style="width: 160px; max-width: 45%; border-radius: 8px;">
</p>
```

### 静态图片
```html
<p style="text-align: center; margin: 24px 0;">
  <img src="..." alt="..." style="max-width: 100%; border-radius: 8px;">
</p>
```

判断：文件名带 `.gif` 或描述是动画 → 小尺寸；其他 → 满宽。

## 排版策略

### 组件选择
- 开头摘要 → 引言卡片（5）
- 每个大章节 → 章节标题（1）
- 核心观点 → 信息框（7）或引言卡片（5）
- 正反对比 → 对比双栏（8）
- 操作步骤 → 步骤卡片（9）
- 详细列举 → 带编号列表（10）
- 文章结尾 → 居中金句（12）
- 章节之间留 `margin: 36px 0`，不要每处都加分割线

### 强调分配
- 每篇三种手法都要出现
- 高亮标记：关键词/术语（频率最高）
- 加粗变色：重要观点
- 下划线装饰：总结语（每篇 2-3 处）

### 节奏与留白
- 正文段落间 `margin: 20px`
- 段落与组件间 `margin: 24px`
- 章节与章节间 `margin: 36px`
- 避免连续堆多个组件，中间用正文过渡

## 技术要求

- 纯 HTML 内联样式，**禁止** `<style>` 或外部 CSS
- 只用安全标签：section, p, span, strong, em, a, h1-h6, ul, ol, li, blockquote, pre, code, table, img, br, hr, div
- 图片占位符：`<!-- IMG:0 -->`、`<!-- IMG:1 -->`
- 不用 SVG（微信不稳定支持）
- 有 padding 的元素加 `box-sizing: border-box`
