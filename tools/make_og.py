"""
製品ページの OGP 画像（assets/og/<製品>_ja.png / _en.png）を作るスクリプト

使い方（リポジトリのフォルダで実行。Pillow が必要）:
    python tools/make_og.py                     # 全製品
    python tools/make_og.py nai-smart-studio    # 指定した製品だけ

製品名の下の一文は、トップページの製品カードのラベル（.product-label）と同じ文言です。
ラベルを変えたら下の P も直して作り直してください。
2行目（\n の後ろ）は小さめのグレーで、検出対象・主な機能・対応形式などの補足を入れます。
R18版はタイムラインに表示されるため、部位名は書かず「成人向け」と用途で表します。
フッターの対応OS（「Windows 10 / 11」など）は tools/platforms.json から読みます。
Mac 対応にしたら、platforms.py の実行と合わせてこのスクリプトも実行してください。
トップページ用の画像は make_og_home.py です。
"""
import io
import json
import sys
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = os.path.join(root, 'assets', 'og')
only = sys.argv[1:]
PCFG = json.load(io.open(os.path.join(root, 'tools', 'platforms.json'), encoding='utf-8'))


def os_label(slug, lang):
    oses = [o for o in ('windows', 'mac') if o in PCFG['products'][slug]]
    return ' · '.join(PCFG['labels'][o]['range_' + lang] for o in oses)


NOTO = 'C:/Windows/Fonts/NotoSansJP-VF.ttf'
W, H = 1200, 630
# note などは画像の左右を切って表示する（note は中央の約 926px 幅だけが見える）。
# アイコンと文字は左右 SIDE px より内側に収め、切られても欠けないようにする。
SIDE = 160
ACC = (97, 80, 165)


def font(size, w='Bold'):
    f = ImageFont.truetype(NOTO, size)
    f.set_variation_by_name(w)
    return f


# slug: icon, name, (edition ja, en) or None, (label ja, label en) as on the top page's product cards
P = {
    'automosaic': ('app_general.png', 'AutoMosaic', ('一般版', 'General'),
                   ('画像の自動モザイク処理\n人物・顔・目・文字・ナンバープレートを検出',
                    'Automatic image mosaicing\nDetects people, faces, eyes, text, and license plates')),
    'automosaic-r18': ('app_R18.png', 'AutoMosaic', ('R18版', 'R18'),
                       ('画像の自動モザイク処理\n成人向けイラスト・実写画像のモザイク処理',
                        'Automatic image mosaicing\nFor adult illustrations and photos')),
    'automosaic-video': ('app_video_general.jpg', 'AutoMosaic Video', ('一般版', 'General'),
                         ('動画の自動モザイク処理\n人物・顔・目・文字・ナンバープレートを検出・追跡',
                          'Automatic video mosaicing\nDetects and tracks people, faces, eyes, text, and license plates')),
    'automosaic-video-r18': ('app_video_R18.jpg', 'AutoMosaic Video', ('R18版', 'R18'),
                             ('動画の自動モザイク処理\n成人向け動画・アニメーションのモザイク処理',
                              'Automatic video mosaicing\nFor adult videos and animations')),
    'ai-paint-cleaner': ('app2.png', 'AI Paint Cleaner', None,
                         ('画像の編集・仕上げ\nAIインペイント・AI補正・背景除去・タグ生成',
                          'Image editing & finishing\nAI inpainting, AI correction, background removal, and tagging')),
    'nai-smart-studio': ('app_nai.png', 'NAI Smart Studio', None,
                         ('NovelAI画像生成支援\n連続生成・プロンプト検索・Tagger',
                          'NovelAI workflow tools\nBatch generation, prompt search, and Tagger')),
    'ai-meta-cleaner': ('app3.png', 'AI Meta Cleaner', ('無料', 'Free'),
                        ('画像メタデータ削除\nPNG・JPEG・WebP・GIF・TIFFに対応',
                         'Image metadata removal\nSupports PNG, JPEG, WebP, GIF, and TIFF')),
    'meta-converter': ('app4.png', 'Meta Converter', None,
                       ('メタデータを保持した画像変換\nPNG・JPEG・WebPへ一括変換、生成情報はそのまま',
                        'Metadata-preserving image conversion\nConverts to PNG, JPEG, or WebP and keeps generation info')),
    'frame-craft': ('app5.png', 'Frame Craft', None,
                    ('動画フレーム抽出・変換\nフレーム・秒間隔での抽出、GIF・WebPアニメ変換',
                     'Video frame extraction & conversion\nExtract by frame or second, convert to GIF or WebP')),
}


def rounded(im, r):
    m = Image.new('L', im.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, im.size[0] - 1, im.size[1] - 1], r, fill=255)
    im.putalpha(m)
    return im


def card(slug, lang):
    icon, name, ed, catch = P[slug]
    li = 0 if lang == 'ja' else 1
    bg = Image.new('RGBA', (W, H), (246, 245, 251, 255))
    blob = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(blob)
    bd.ellipse([-260, -200, 620, 760], fill=ACC + (46,))
    bd.ellipse([820, -260, 1460, 300], fill=ACC + (22,))
    bg.alpha_composite(blob.filter(ImageFilter.GaussianBlur(80)))

    # medium icon (about 70% of the previous simple version)
    ic = Image.open(os.path.join(root, 'assets', 'icons', icon)).convert('RGBA')
    ic.thumbnail((208, 208), Image.LANCZOS)
    if ic.getextrema()[3][0] == 255:
        ic = rounded(ic, 28)
    ix = SIDE
    iy = (H - ic.height) // 2 - 16
    # 影はアイコンの形（透過部分を除いた輪郭）に合わせる。丸いアイコンには丸い影が付く。
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sh.paste((40, 30, 90, 80), (ix + 4, iy + 16), ic.getchannel('A').point(lambda v: 255 if v > 127 else 0))
    bg.alpha_composite(sh.filter(ImageFilter.GaussianBlur(20)))
    bg.alpha_composite(ic, (ix, iy))

    d = ImageDraw.Draw(bg)
    L = ix + 208 + 56
    maxw = W - SIDE - L
    nf = font(70, 'Bold')
    while d.textlength(name, font=nf) > maxw:
        nf = font(nf.size - 2, 'Bold')
    cf = font(38 if lang == 'ja' else 36, 'Medium')
    label, *sub = catch[li].split('\n')
    while d.textlength(label, font=cf) > maxw:
        cf = font(cf.size - 1, 'Medium')
    if sub:
        sf = font(26 if lang == 'ja' else 25, 'Regular')
        while d.textlength(sub[0], font=sf) > maxw:
            sf = font(sf.size - 1, 'Regular')
    block = int(nf.size * 1.25) + (66 if ed else 14) + int(cf.size * 1.5) + (int(sf.size * 1.5) if sub else 0)
    y = (H - block) // 2 - 16
    d.text((L, y - int(nf.size * 0.12)), name, font=nf, fill=(28, 26, 40))
    y += int(nf.size * 1.25)
    if ed:
        ef = font(26, 'Bold')
        e = ed[li]
        ew = d.textlength(e, font=ef)
        d.rounded_rectangle([L, y, L + ew + 36, y + 46], 23, fill=ACC)
        d.text((L + 18, y + 3), e, font=ef, fill='white')
        y += 66
    else:
        y += 14
    d.text((L, y), label, font=cf, fill=(62, 58, 84))
    y += int(cf.size * 1.5)
    if sub:
        d.text((L, y + 2), sub[0], font=sf, fill=(104, 100, 124))

    ff = font(24, 'Bold')
    d.text((L, H - 86), 'nekzuk Software', font=ff, fill=ACC)
    d.text((L + d.textlength('nekzuk Software', font=ff) + 18, H - 86), os_label(slug, lang), font=font(22, 'Regular'), fill=(120, 116, 140))
    fn = f'{slug}_{lang}.png'
    bg.convert('RGB').save(os.path.join(out, fn), optimize=True)
    print(fn, end=' ')


for s in P:
    if only and s not in only:
        continue
    card(s, 'ja')
    card(s, 'en')
