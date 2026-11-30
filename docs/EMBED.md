# Putting the calculator on a Google Site

The page is one self-contained HTML file (`docs/index.html`). Google Sites
will not take it as a paste — its **Embed code** box caps out far below this
file's size, and it sandboxes whatever you give it in an iframe anyway. So
host the file once, then embed it by URL.

## 1. Publish the file with GitHub Pages

In this repository: **Settings → Pages**, then set

- **Source**: Deploy from a branch
- **Branch**: `claude/magical-goldberg-mnawt6`, folder **`/docs`**

Save. A minute or so later the page is live at

    https://wwwwwwwwww868.github.io/crypto-ai/

Pages serves from one branch, so if you later merge this work into the
default branch (`claude/ai-crypto-trading-bot-fp1v3i`), point Pages there
instead. Pages on a private repository needs a paid plan; this repository
is public, so it is free.

## 2. Paste this into Google Sites

In the Sites editor: **Insert → Embed → Embed code**, paste, then **Next →
Insert**.

```html
<iframe src="https://wwwwwwwwww868.github.io/crypto-ai/?embed=1"
        style="width:100%;height:780px;border:0"
        title="Calculator" loading="lazy"></iframe>
```

Then drag the block wider and taller in the editor — the iframe fills
whatever box you give it. 780px suits the calculator; the arcade wants
about 950px, so size for the arcade if people will find the code.

**Insert → Embed → By URL** also works and needs no HTML, but Sites picks
the frame size itself and you cannot pass `?embed=1`.

## What `?embed=1` does

Hides the article and tightens the page padding, so the frame holds just the
calculator instead of a long article with a calculator on top. A small
**Open full page ↗** link appears bottom-right, which opens the whole thing
in a new tab. Drop the parameter and you get the normal page.

## Known quirks inside an embed

- **Best scores may not save.** Browsers block storage for third-party
  frames. The page handles that — everything still plays, scores just do not
  persist. They work fine in the full-page tab.
- **Click the frame once before typing.** Keyboard input goes to whatever the
  browser considers focused. Once the frame has focus, the games swallow the
  arrow keys and Space, so the Sites page behind will not scroll while you
  play.
- **The secret code still works**: type `1111` then `=`. Visitors who do not
  know it see a plain calculator, which is the point.
- Google Sites strips `<script>` from embed code but allows `<iframe>`, which
  is why the snippet above is an iframe and not the page itself.

## Anywhere else

The same iframe works in Notion, Confluence, WordPress, Canvas and most CMSes.
To host somewhere other than Pages, upload `docs/index.html` to any static
host (Netlify drop, Cloudflare Pages, S3) and swap the `src`.
