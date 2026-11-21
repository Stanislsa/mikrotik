from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / 'archive' / 'memoire' / 'figures'
OUT.mkdir(parents=True, exist_ok=True)
NAVY='#17365D'; BLUE='#2F75B5'; PALE='#EAF2F8'; GREEN='#70AD47'; PALEG='#E2F0D9'; GOLD='#D6A800'; PALEY='#FFF2CC'; ORANGE='#ED7D31'; PALEO='#FCE4D6'; GRAY='#526579'; LIGHT='#F4F6F8'; WHITE='#FFFFFF'; RED='#C00000'
FONT='/Windows/Fonts/arial.ttf'; BOLD='/Windows/Fonts/arialbd.ttf'
def fonts(): return ImageFont.truetype(FONT,24),ImageFont.truetype(BOLD,27),ImageFont.truetype(FONT,19),ImageFont.truetype(FONT,16),ImageFont.truetype(BOLD,19)
def center(draw,xy,text,font,fill):
    x1,y1,x2,y2=xy; lines=text.split('\n'); heights=[draw.textbbox((0,0),s,font=font)[3] for s in lines]; total=sum(heights)+7*(len(lines)-1); y=(y1+y2-total)/2
    for s,h in zip(lines,heights):
        w=draw.textbbox((0,0),s,font=font)[2]; draw.text(((x1+x2-w)/2,y),s,font=font,fill=fill); y+=h+7
def rounded(draw,box,fill,outline=BLUE,r=18,width=3): draw.rounded_rectangle(box,radius=r,fill=fill,outline=outline,width=width)
def arrow(draw,pts,color=GRAY,width=4):
    draw.line(pts,fill=color,width=width,joint='curve')
    x,y=pts[-1]; px,py=pts[-2]; import math
    a=math.atan2(y-py,x-px); L=15; spread=.55
    draw.polygon([(x,y),(x-L*math.cos(a-spread),y-L*math.sin(a-spread)),(x-L*math.cos(a+spread),y-L*math.sin(a+spread))],fill=color)

def entity(draw,box,title,fields,fill,edge):
    x1,y1,x2,y2=box; rounded(draw,box,fill,edge,16,4); draw.rounded_rectangle((x1,y1,x2,y1+48),radius=15,fill=edge); draw.rectangle((x1,y1+28,x2,y1+48),fill=edge); center(draw,(x1+8,y1+3,x2-8,y1+45),title,BOLD and ImageFont.truetype(BOLD,20),WHITE)
    y=y1+62
    for f in fields:
        draw.text((x1+18,y),f,font=ImageFont.truetype(FONT,17),fill=NAVY); y+=24

# Diagramme 1 : données
im=Image.new('RGB',(1700,1000),WHITE); d=ImageDraw.Draw(im); ftitle,fbold,fbody,small,fhead=fonts()
d.text((70,45),'MODÈLE SIMPLIFIÉ DES DONNÉES',font=ftitle,fill=NAVY)
d.text((70,88),'Contrôle d’accès universitaire — vue conceptuelle',font=fbody,fill=GRAY)
boxes={'USER':(75,245,315,440),'GROUP':(430,245,670,440),'COURSE':(790,245,1030,440),'TIME':(790,570,1030,765),'ROLE':(75,625,315,790),'USERROLE':(420,640,680,775),'SESSION':(1175,245,1465,440),'EVENT':(1175,570,1465,765)}
# edges first
arrow(d,[(315,350),(430,350)])
arrow(d,[(315,410),(350,410),(350,690),(420,690)])
arrow(d,[(315,705),(420,705)])
arrow(d,[(550,440),(550,515),(750,515),(750,640),(790,640)])
arrow(d,[(910,440),(910,570)])
arrow(d,[(235,245),(235,205),(1315,205),(1315,245)])
arrow(d,[(315,425),(340,825),(1320,825),(1320,765)])
entity(d,boxes['USER'],'UTILISATEUR',['id • matricule','statut • type'],PALE,BLUE)
entity(d,boxes['GROUP'],'GROUPE',['id • nom','niveau / filière'],PALEG,GREEN)
entity(d,boxes['COURSE'],'COURS',['id • intitulé','statut'],PALEY,GOLD)
entity(d,boxes['TIME'],'CRÉNEAU',['id • début / fin','jour / date • statut'],PALEY,GOLD)
entity(d,boxes['ROLE'],'RÔLE',['id • nom'],PALE,BLUE)
entity(d,boxes['USERROLE'],'ATTRIBUTION DE RÔLE',['user_id • role_id'],LIGHT,GRAY)
entity(d,boxes['SESSION'],'SESSION D’ACCÈS',['id • état','ouverture / fermeture'],PALEO,ORANGE)
entity(d,boxes['EVENT'],'ÉVÉNEMENT D’AUDIT',['id • type • date','résultat'],PALEO,ORANGE)
# labels
for xy,txt in [((335,320),'rattaché à'),((335,665),'attribution'),((340,718),'rôle'),((580,520),'planifie'),((925,490),'concerne'),((730,185),'ouvre'),((760,805),'trace')]: d.text(xy,txt,font=small,fill=GRAY)
d.rounded_rectangle((75,875,1465,950),radius=12,fill=LIGHT,outline='#B8C4CE',width=2)
center(d,(90,882,1450,940),'Schéma conceptuel : vérifier les cardinalités et les champs avec le modèle de données effectivement livré.',small,GRAY)
im.save(OUT/'resultat1_modele_donnees.jpg',quality=94,subsampling=0)

# Diagramme 2 : flux de décision
im=Image.new('RGB',(1500,1500),WHITE); d=ImageDraw.Draw(im)
d.text((70,40),'CHEMIN DE DÉCISION D’ACCÈS',font=ftitle,fill=NAVY)
d.text((70,84),'La décision métier ne vaut pas confirmation du routeur',font=fbody,fill=GRAY)
def diamond(cx,cy,w,h,text):
    pts=[(cx,cy-h//2),(cx+w//2,cy),(cx,cy+h//2),(cx-w//2,cy)]; d.polygon(pts,fill=PALEY); d.line(pts+[pts[0]],fill=GOLD,width=4); center(d,(cx-w//2+14,cy-h//2+8,cx+w//2-14,cy+h//2-8),text,small,NAVY)
def box(cx,cy,w,h,text,fill,edge=BLUE,font=small):
    b=(cx-w//2,cy-h//2,cx+w//2,cy+h//2); rounded(d,b,fill,edge,18,4); center(d,b,text,font,NAVY)
# nodes
box(750,155,300,74,'Demande de connexion',PALE,BLUE,fhead)
diamond(750,295,300,140,'Compte présent\net actif ?')
box(1210,295,400,92,'REFUS\nCompte invalide ou désactivé',PALEO,RED)
diamond(750,465,300,140,'Exception de refus\napplicable ?')
box(1210,465,400,92,'REFUS\nException de refus active',PALEO,RED)
diamond(750,635,300,140,'Étudiant ?')
diamond(350,835,330,150,'Créneau actif pour son groupe ?\nDébut inclus, fin exclue')
box(1160,835,420,104,'PERSONNEL\nPolitique à confirmer par l’université',LIGHT,GRAY)
box(700,835,330,100,'DÉCISION MÉTIER\nAdmissible selon les règles',PALE,BLUE,fhead)
box(220,1050,250,92,'REFUS\nAucun créneau actif',PALEO,RED)
box(700,1050,330,92,'Commande à l’adaptateur\nSimulateur ou réseau', '#E4DFEC','#8064A2')
box(700,1245,470,112,'CONFIRMATION DU ROUTEUR\nSans confirmation : ne pas afficher « actif »',PALEO,ORANGE)
# arrows paths with branch labels
arrow(d,[(750,192),(750,225)])
arrow(d,[(900,295),(1010,295)])
d.text((925,270),'Non',font=small,fill=RED)
arrow(d,[(750,365),(750,395)])
d.text((765,376),'Oui',font=small,fill=GREEN)
arrow(d,[(900,465),(1010,465)],RED)
d.text((925,445),'Oui',font=small,fill=RED)
arrow(d,[(750,535),(750,565)])
d.text((765,550),'Non / autorisation',font=small,fill=GRAY)
arrow(d,[(650,670),(430,785)])
d.text((525,695),'Oui',font=small,fill=GREEN)
arrow(d,[(850,670),(1015,785)],GRAY)
d.text((905,700),'Non',font=small,fill=GRAY)
arrow(d,[(350,910),(260,1004)],RED)
d.text((320,958),'Non',font=small,fill=RED)
arrow(d,[(515,835),(535,835)],GREEN)
d.text((520,805),'Oui',font=small,fill=GREEN)
arrow(d,[(700,885),(700,1004)],BLUE)
arrow(d,[(700,1096),(700,1188)],ORANGE)
# footer
d.rounded_rectangle((70,1390,1430,1450),radius=12,fill=LIGHT,outline='#B8C4CE',width=2)
center(d,(85,1396,1415,1444),'Règles locales du prototype. Les choix institutionnels et l’intégration physique restent à valider.',small,GRAY)
im.save(OUT/'resultat1_decision_acces.jpg',quality=94,subsampling=0)
print('created',OUT/'resultat1_modele_donnees.jpg',OUT/'resultat1_decision_acces.jpg')
