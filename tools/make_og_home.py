import sys,os
from PIL import Image,ImageDraw,ImageFont,ImageFilter
# トップページ用の OGP 画像（assets/og/index_ja.png / index_en.png）を作るスクリプト
# 使い方: python tools/make_og_home.py （リポジトリのフォルダで実行。Pillow が必要）
# 製品を増やしたら下の icons にアイコンを足してください。対応OSは画像に入れていません。
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); F='C:/Windows/Fonts/'
font=lambda s,b=False: ImageFont.truetype(F+('YuGothB.ttc' if b else 'YuGothM.ttc'),s)
W,H=1200,630; ACC=(97,80,165)
# note などは画像の左右を切って表示する（note は中央の約 926px 幅だけが見える）ので、左右 M px より内側に収める。
M=160
icons=['app_general.png','app_R18.png','app_video_general.jpg','app_video_R18.jpg','app_nai.png','app2.png','app3.png','app4.png','app5.png']
for lang,tag,sub in [('ja','画像・動画制作のためのデスクトップアプリ','自動モザイク / 画像生成・編集 / 変換・整理 ― Windows・Mac向けツール'),('en','Desktop apps for image and video work','Auto mosaic / image generation & editing / conversion — tools for Windows and Mac')]:
    bg=Image.new('RGB',(W,H),(246,245,251))
    blob=Image.new('RGBA',(W,H),(0,0,0,0)); dd=ImageDraw.Draw(blob); dd.ellipse([-200,-300,700,400],fill=(97,80,165,36)); dd.ellipse([700,250,1500,900],fill=(97,80,165,30)); blob=blob.filter(ImageFilter.GaussianBlur(70)); bg.paste(blob,(0,0),blob)
    d=ImageDraw.Draw(bg)
    bf=font(30,True); d.text((M,90),'nekzuk Software',font=bf,fill=ACC)
    # 見出しはトップページの h1 と同じ文言。幅に収まるまで文字を小さくする。
    tf=font(64 if lang=='ja' else 62,True)
    while d.textlength(tag,font=tf)>W-2*M: tf=font(tf.size-1,True)
    d.text((M,150+(64-tf.size)//2),tag,font=tf,fill=(28,26,40))
    sf=font(26)
    while d.textlength(sub,font=sf)>W-2*M: sf=font(sf.size-1)
    d.text((M,240),sub,font=sf,fill=(80,76,100))
    n=len(icons); size=84; gap=(W-2*M-n*size)/(n-1); y=360
    for i,ic in enumerate(icons):
        im=Image.open(os.path.join(root,'assets/icons',ic)).convert('RGBA'); im.thumbnail((size,size),Image.LANCZOS)
        x=int(M+i*(size+gap)); 
        # 影はアイコンの形に合わせる（背景が透過の丸いアイコンには丸い影）。四角いアイコンは従来どおり角丸の影。
        sh=Image.new('RGBA',(W,H),(0,0,0,0))
        if im.getextrema()[3][0]==255: ImageDraw.Draw(sh).rounded_rectangle([x,y+8,x+im.width,y+8+im.height],20,fill=(40,30,90,60))
        else: sh.paste((40,30,90,60),(x,y+8+(size-im.height)//2),im.getchannel('A').point(lambda v:255 if v>127 else 0))
        sh=sh.filter(ImageFilter.GaussianBlur(10)); bg.paste(sh,(0,0),sh)
        bg.paste(im,(x,y+(size-im.height)//2),im)
    d.text((M,H-80),'nekzuk.com',font=font(24,True),fill=(120,116,140))
    bg.save(os.path.join(root,'assets/og',f'index_{lang}.png'),optimize=True)
