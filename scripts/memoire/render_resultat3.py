from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import math
out = Path(__file__).resolve().parents[2] / 'archive' / 'memoire' / 'figures'
out.mkdir(parents=True, exist_ok=True)
NAVY='#17365D'; BLUE='#2F75B5'; PALE='#EAF2F8'; GREEN='#70AD47'; PALEG='#E2F0D9'; GOLD='#D6A800'; PALEY='#FFF2CC'; ORANGE='#ED7D31'; PALEO='#FCE4D6'; GRAY='#526579'; LIGHT='#F4F6F8'; WHITE='#FFFFFF'; RED='#C00000'; PURPLE='#8064A2'
FONT='/Windows/Fonts/arial.ttf'; BOLD='/Windows/Fonts/arialbd.ttf'
def f(n,b=False):return ImageFont.truetype(BOLD if b else FONT,n)
def center(d,b,text,ft,fill=NAVY):
 x1,y1,x2,y2=b; ss=text.split('\n'); hs=[d.textbbox((0,0),s,font=ft)[3] for s in ss]; y=(y1+y2-sum(hs)-7*(len(ss)-1))/2
 for s,h in zip(ss,hs):
  d.text(((x1+x2-d.textbbox((0,0),s,font=ft)[2])/2,y),s,font=ft,fill=fill); y+=h+7
def box(d,b,text,fill,edge=BLUE,ft=None):
 d.rounded_rectangle(b,radius=18,fill=fill,outline=edge,width=4); center(d,b,text,ft or f(21,True))
def arrow(d,pts,color=GRAY,width=4):
 d.line(pts,fill=color,width=width,joint='curve'); x,y=pts[-1]; px,py=pts[-2]; a=math.atan2(y-py,x-px); L=15; d.polygon([(x,y),(x-L*math.cos(a-.55),y-L*math.sin(a-.55)),(x-L*math.cos(a+.55),y-L*math.sin(a+.55))],fill=color)
# Figure 5: controls and audit trail
im=Image.new('RGB',(1600,1200),WHITE); d=ImageDraw.Draw(im)
d.text((60,35),'RÉSULTAT 3 : SÉCURITÉ ET TRAÇABILITÉ',font=f(31,True),fill=NAVY)
d.text((60,82),'Contrôles présents dans le code et limites de leur validation',font=f(22),fill=GRAY)
box(d,(80,180,380,280),'Demande de connexion',PALE,BLUE,f(21,True))
box(d,(530,180,870,280),'Vérification du mot de passe\nHachage Argon2',PALEG,GREEN,f(20,True))
box(d,(1050,180,1500,280),'Échec de connexion\nRéponse refusée',PALEO,RED,f(20,True))
arrow(d,[(380,230),(530,230)],BLUE); arrow(d,[(870,230),(1050,230)],GREEN)
box(d,(530,370,870,480),'Session liée au compte\nVersion contrôlée',PALE,BLUE,f(20,True))
arrow(d,[(700,280),(700,370)],BLUE)
box(d,(90,570,430,690),'Requête de modification\nJeton CSRF vérifié',PALEY,GOLD,f(20,True))
box(d,(585,570,925,690),'Accès accepté ou refusé\nDécision appliquée par l’API',PALE,BLUE,f(20,True))
arrow(d,[(620,480),(400,570)],GRAY); arrow(d,[(800,480),(800,570)],GRAY)
box(d,(1090,570,1500,690),'En-têtes de sécurité\nCSP • anti-cadrage • cache',LIGHT,PURPLE,f(19,True))
arrow(d,[(925,630),(1090,630)],GRAY)
box(d,(530,790,1000,900),'Événement d’audit\nType • résultat • motif • date\nSans mot de passe ni jeton réseau',PALEO,ORANGE,f(20,True))
arrow(d,[(750,690),(750,790)],ORANGE)
box(d,(530,1000,1000,1095),'Rétention configurable\nPurge désactivée par défaut',LIGHT,PURPLE,f(20,True))
arrow(d,[(765,900),(765,1000)],PURPLE)
d.rounded_rectangle((70,1130,1530,1175),radius=9,fill=LIGHT,outline='#B8C4CE',width=2)
center(d,(85,1133,1515,1172),'Ces contrôles sont documentés dans le dépôt ; leur présence ne vaut ni audit indépendant ni certification.',f(16),GRAY)
im.save(out/'resultat3_securite_audit.jpg',quality=94,subsampling=0)
# Figure 6: recorded test category counts
im=Image.new('RGB',(1500,950),WHITE); d=ImageDraw.Draw(im)
d.text((65,42),'RÉSULTAT 3 : TESTS DE SÉCURITÉ DOCUMENTÉS',font=f(30,True),fill=NAVY)
d.text((65,93),'Nombre de tests réussis par catégorie dans le rapport de phase 3A',font=f(21),fill=GRAY)
x0,y0,x1,y1=180,190,1380,720; d.line((x0,y1,x1,y1),fill=GRAY,width=3); d.line((x0,y0,x0,y1),fill=GRAY,width=3)
for val in range(0,9,2):
 y=y1-int(val/8*(y1-y0)); d.line((x0,y,x1,y),fill='#DDE3E8',width=2); d.text((132,y-13),str(val),font=f(17),fill=GRAY)
data=[('Sécurité API',6,BLUE),('Configuration',5,GREEN),('API RADIUS',5,GOLD)]
for i,(label,val,color) in enumerate(data):
 x=360+i*330; h=int(val/8*(y1-y0)); d.rounded_rectangle((x,y1-h,x+180,y1),radius=13,fill=color); d.text((x+70,y1-h-42),str(val),font=f(27,True),fill=NAVY); center(d,(x-50,y1+14,x+230,y1+75),label,f(19,True),NAVY)
d.rounded_rectangle((100,805,1400,885),radius=12,fill=LIGHT,outline='#B8C4CE',width=2)
center(d,(120,810,1380,880),'Les nombres décrivent des tests automatisés réussis. Ils ne mesurent pas une conformité complète et ne remplacent pas un audit de sécurité.',f(18),GRAY)
im.save(out/'resultat3_tests_securite.jpg',quality=94,subsampling=0)
print('Figures créées')
