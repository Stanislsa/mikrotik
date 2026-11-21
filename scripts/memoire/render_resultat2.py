from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import math
out = Path(__file__).resolve().parents[2] / 'archive' / 'memoire' / 'figures'
out.mkdir(parents=True, exist_ok=True)
NAVY='#17365D'; BLUE='#2F75B5'; PALE='#EAF2F8'; GREEN='#70AD47'; PALEG='#E2F0D9'; GOLD='#D6A800'; PALEY='#FFF2CC'; ORANGE='#ED7D31'; PALEO='#FCE4D6'; GRAY='#526579'; LIGHT='#F4F6F8'; WHITE='#FFFFFF'; RED='#C00000'; PURPLE='#8064A2'
FONT='/Windows/Fonts/arial.ttf'; BOLD='/Windows/Fonts/arialbd.ttf'
def font(size,b=False): return ImageFont.truetype(BOLD if b else FONT,size)
def center(d,box,text,f,fill=NAVY):
 x1,y1,x2,y2=box; lines=text.split('\n'); hs=[d.textbbox((0,0),s,font=f)[3] for s in lines]; y=(y1+y2-sum(hs)-7*(len(hs)-1))/2
 for s,h in zip(lines,hs):
  w=d.textbbox((0,0),s,font=f)[2]; d.text(((x1+x2-w)/2,y),s,font=f,fill=fill); y+=h+7
def box(d,b,text,fill,edge=BLUE,f=None):
 d.rounded_rectangle(b,radius=18,fill=fill,outline=edge,width=4); center(d,b,text,f or font(24,True))
def arrow(d,pts,color=GRAY,width=4):
 d.line(pts,fill=color,width=width,joint='curve'); x,y=pts[-1]; px,py=pts[-2]; a=math.atan2(y-py,x-px); L=16
 d.polygon([(x,y),(x-L*math.cos(a-.55),y-L*math.sin(a-.55)),(x-L*math.cos(a+.55),y-L*math.sin(a+.55))],fill=color)
# Figure 1: RADIUS and session life cycle
im=Image.new('RGB',(1700,1280),WHITE); d=ImageDraw.Draw(im)
d.text((65,35),'RÉSULTAT 2 — AUTHENTIFICATION ET CYCLE DE SESSION',font=font(31,True),fill=NAVY)
d.text((65,82),'Flux prévu et fonctions couvertes par les tests du prototype',font=font(22),fill=GRAY)
box(d,(75,205,355,315),'MikroTik\nNAS / point d’accès',PALE,BLUE,font(22,True))
box(d,(500,205,835,315),'FreeRADIUS\nAuthentification RADIUS',PALEG,GREEN,font(22,True))
box(d,(1035,205,1535,315),'API privée FastAPI\nContrôle TLS et jeton de service',PALE,BLUE,font(22,True))
arrow(d,[(355,260),(500,260)],BLUE); center(d,(370,210,490,245),'UDP 1812',font(17),GRAY)
arrow(d,[(835,260),(1035,260)],BLUE); center(d,(850,205,1025,245),'HTTPS / REST',font(17),GRAY)
box(d,(1035,435,1535,545),'Décision d’accès\nIdentité • statut • règle horaire',PALEY,GOLD,font(22,True))
arrow(d,[(1285,315),(1285,435)],GRAY)
box(d,(510,435,840,545),'Refus\nRéponse Access-Reject',PALEO,RED,font(22,True))
box(d,(510,650,840,760),'Acceptation\nSession créée « pending »',PALEG,GREEN,font(22,True))
arrow(d,[(1035,480),(900,480)],RED); center(d,(905,435,1020,470),'Non',font(18,True),RED)
arrow(d,[(1285,545),(1285,600),(675,600),(675,650)],GREEN); center(d,(930,565,1030,598),'Oui',font(18,True),GREEN)
# Le refus est une issue terminale : aucun lien vers l’acceptation.
box(d,(75,880,400,990),'Accounting Start\nSession marquée active',PALE,BLUE,font(21,True))
box(d,(510,880,840,990),'Interim-Update\nCompteurs et durée mis à jour',PALEY,GOLD,font(21,True))
box(d,(1035,880,1360,990),'Accounting Stop\nSession clôturée et tracée',PALEO,ORANGE,font(21,True))
arrow(d,[(675,760),(675,825),(235,825),(235,880)],BLUE)
arrow(d,[(400,935),(510,935)],GRAY); arrow(d,[(840,935),(1035,935)],GRAY)
box(d,(510,1080,840,1185),'Expiration ou révocation\nConfirmation réseau requise',LIGHT,PURPLE,font(20,True))
arrow(d,[(1200,990),(1200,1030),(840,1030),(840,1125)],ORANGE)
d.rounded_rectangle((70,1210,1600,1250),radius=9,fill=LIGHT,outline='#B8C4CE',width=2)
center(d,(85,1213,1585,1248),'Schéma fonctionnel tiré des rapports et tests du dépôt ; il ne prouve pas une recette avec un MikroTik physique.',font(16),GRAY)
im.save(out/'resultat2_flux_radius_sessions.jpg',quality=94,subsampling=0)
# Figure 2: test counts
im=Image.new('RGB',(1450,900),WHITE); d=ImageDraw.Draw(im)
d.text((70,48),'RÉSULTAT 2 — SYNTHÈSE DES TESTS DOCUMENTÉS',font=font(31,True),fill=NAVY)
d.text((70,100),'Exécution SQLite consignée dans le rapport de phase 3A',font=font(22),fill=GRAY)
# chart frame
x0,y0,x1,y1=160,210,1280,655
d.line((x0,y1,x1,y1),fill=GRAY,width=3); d.line((x0,y0,x0,y1),fill=GRAY,width=3)
for val in range(0,71,10):
 y=y1-int(val/70*(y1-y0)); d.line((x0,y,x1,y),fill='#DDE3E8',width=2); d.text((105,y-14),str(val),font=font(17),fill=GRAY)
# bars 47 and17
bars=[(380,47,GREEN,'Tests réussis'),(820,17,ORANGE,'Tests ignorés')]
for x,val,color,label in bars:
 h=int(val/70*(y1-y0)); d.rounded_rectangle((x,y1-h,x+220,y1),radius=15,fill=color); d.text((x+75,y1-h-46),str(val),font=font(30,True),fill=NAVY); center(d,(x-65,y1+15,x+285,y1+60),label,font(22,True),NAVY)
# note
d.rounded_rectangle((105,755,1340,835),radius=12,fill=LIGHT,outline='#B8C4CE',width=2)
center(d,(125,762,1320,828),'Total rapporté : 47 réussis et 17 ignorés. Les tests PostgreSQL sont ignorés faute de TEST_DATABASE_URL.\nCes chiffres ne mesurent ni le débit réseau ni la performance du routeur.',font(19),GRAY)
im.save(out/'resultat2_bilan_tests.jpg',quality=94,subsampling=0)
print('Figures créées')

