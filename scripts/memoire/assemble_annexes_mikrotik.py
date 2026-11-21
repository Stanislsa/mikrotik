from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from pathlib import Path

root=Path(__file__).resolve().parents[2]
versions=root/'archive'/'memoire'/'versions'
figures=root/'archive'/'memoire'/'figures'
src=versions/'MEMOIRE_MIKROTIK_PLAN_NTSOA_COMPLET.docx'
out=versions/'MEMOIRE_MIKROTIK_PLAN_NTSOA_ANNEXES_COMPLETES.docx'
imgdir=root/'archive'/'memoire'/'annexes_mikrotik'
doc=Document(str(src))
# Find the actual table-of-contents heading at the end, preserving all preceding content/styles.
anchor=next(p for p in doc.paragraphs if p.text.strip().upper()=='TABLE DES MATIERES' and p.style.name=='Heading 1')
items=[]
def para(text='',style=None,bold=False,align=None):
 p=doc.add_paragraph(style=style)
 if text:
  r=p.add_run(text); r.bold=bold
 if align is not None: p.alignment=align
 items.append(p._p); return p
def heading(text,level=1): return para(text,style=f'Heading {level}')
def caption(text): return para(text,style='Caption')
def picture(path,width=6.1):
 p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
 p.add_run().add_picture(str(path),width=Inches(width)); items.append(p._p)
def table(headers,rows,widths=None):
 t=doc.add_table(rows=1,cols=len(headers)); t.style='Table Grid'; t.alignment=WD_TABLE_ALIGNMENT.CENTER
 for i,h in enumerate(headers):
  c=t.rows[0].cells[i]; c.text=h; c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
  for r in c.paragraphs[0].runs: r.bold=True
  shd=OxmlElement('w:shd'); shd.set(qn('w:fill'),'D9EAF7'); c._tc.get_or_add_tcPr().append(shd)
 for row in rows:
  cells=t.add_row().cells
  for i,val in enumerate(row): cells[i].text=str(val); cells[i].vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
 items.append(t._tbl); return t

heading('ANNEXES COMPLEMENTAIRES',1)
para("Ces annexes rassemblent les schémas de conception, les éléments de configuration et les preuves disponibles pour le projet de contrôle d’accès MikroTik. Les illustrations de conception ne constituent pas des captures d’écran de l’équipement. Les essais physiques non réalisés sont signalés comme tels.")
heading('ANNEXE A : DIAGRAMMES DU PROJET',1)
figs=[
 ('A.1. Décision d’autorisation d’accès','resultat1_decision_acces.jpg','Le schéma présente les règles métier de décision. Un refus explicite prévaut sur une autorisation générale. Un compte inactif ou hors plage horaire ne reçoit pas d’autorisation. La décision applicative ne prouve pas à elle seule que le routeur a appliqué la coupure.'),
 ('A.2. Modèle conceptuel des données','resultat1_modele_donnees.jpg','Cette vue décrit les entités principales et leurs relations. Elle représente le modèle conceptuel du projet ; les noms et contraintes doivent être rapprochés du schéma réellement déployé avant toute interprétation comme modèle physique.'),
 ('A.3. Échanges RADIUS et cycle des sessions','resultat2_flux_radius_sessions.jpg','Le diagramme illustre les échanges attendus entre client, application, serveur RADIUS et équipement. Les échanges RADIUS testés en laboratoire sont distincts d’une intégration fonctionnelle validée sur le hAP ac².'),
 ('A.4. États d’une session d’accès','annexe_cycle_session.png','Le cycle distingue une demande en attente, une session active, une fermeture ou un refus, puis une révocation. Une révocation demandée par l’application doit être confirmée par l’équipement ou le serveur concerné.'),
 ('A.5. Contrôles de sécurité recensés','resultat3_securite_audit.jpg','Cette synthèse décrit des protections du code et des contrôles recensés. Elle ne constitue ni une certification, ni un audit exhaustif du routeur.'),
 ('A.6. Topologie du laboratoire','image18.png','La topologie décrit l’environnement de laboratoire. Les éléments Docker et les essais simulés ne doivent pas être présentés comme une preuve de fonctionnement sur le routeur physique.')]
for title,file,explain in figs:
 heading(title,2)
 path=(imgdir/file) if file=='annexe_cycle_session.png' else (figures/file if file.endswith('.jpg') else Path(r'C:\Users\Admin\AppData\Local\Temp\mikrotik_memoire_images')/file)
 if path.exists(): picture(path)
 else: para(f'[Illustration à insérer : {file}. Le fichier source n’est pas disponible dans le dépôt.]')
 caption('Source : documents et schémas du projet, adaptés pour le mémoire.')
 para(explain)
heading('ANNEXE B : ÉTAT CONSTATÉ DU ROUTEUR',1)
para('L’audit matériel consigné dans le dépôt identifie un MikroTik hAP ac² (RBD52G-5HacD2HnD) sous RouterOS 6.49.19 stable. Le bridge utilise 192.168.88.1/24 et le DHCP est actif sur le bridge. Les informations personnelles et identifiants réseau ne sont pas reproduits ici.')
table(['Élément vérifié','État constaté','Conséquence pour le projet'],[
 ('HotSpot','Installé, mais non configuré / désactivé lors de l’audit.','Le portail captif n’a pas été validé sur l’équipement.'),
 ('RADIUS','Aucun serveur RADIUS déclaré sur le routeur.','L’authentification RADIUS physique reste à configurer et à tester.'),
 ('Accès sécurisé Web/API','www-ssl 443 et api-ssl 8729 actifs ; certificat absent.','La connexion chiffrée doit être configurée avec un certificat valide avant validation.'),
 ('Services hérités','Telnet et FTP étaient activés dans l’état relevé.','À désactiver après vérification des accès d’administration de remplacement.'),
 ('Essais fonctionnels','Aucune validation de bout en bout sur le hAP documentée.','Ne pas déclarer le HotSpot, la révocation ou l’accounting physique opérationnels.')])
caption('Tableau B.1. Synthèse de l’audit du hAP ac². Source : rapport d’audit matériel du projet.')
heading('ANNEXE C : CAPTURES WINBOX À INSÉRER',1)
para('Insérer chaque capture réelle à l’emplacement indiqué, puis conserver juste dessous sa description entre parenthèses. Avant insertion, masquer les numéros de série, adresses MAC, mots de passe, secrets RADIUS et données personnelles.')
captures=[
 ('C.1. Identification du routeur','(Capture de WinBox dans System > Resources, montrant le modèle hAP ac² et la version RouterOS. Masquer le numéro de série et les adresses MAC.)'),
 ('C.2. Bridge et ports','(Capture des fenêtres Bridge et Ports, montrant le bridge LAN et les interfaces qui lui sont associées.)'),
 ('C.3. Adresse du réseau local','(Capture de IP > Addresses, montrant l’adresse de passerelle du réseau local, par exemple 192.168.88.1/24 si cette valeur est toujours celle de la configuration testée.)'),
 ('C.4. Serveur DHCP','(Capture de IP > DHCP Server et de l’onglet Networks ou Leases, montrant le service et une attribution d’adresse à un client de test.)'),
 ('C.5. Réseau sans fil','(Capture de la configuration Wi-Fi correspondant au paquet installé sur le routeur. Masquer la clé Wi-Fi et les informations permettant d’identifier un réseau privé.)'),
 ('C.6. Profil et serveur HotSpot','(Capture de IP > Hotspot, montrant le serveur et le profil effectivement configurés sur l’interface de test.)'),
 ('C.7. Paramètres RADIUS','(Capture de la fenêtre RADIUS et de la preuve de test associée. Masquer le secret partagé et toute donnée d’authentification.)'),
 ('C.8. Certificat et services de gestion','(Capture de System > Certificates et IP > Services après sécurisation, montrant le certificat utilisé et les services d’administration conservés.)'),
 ('C.9. Authentification acceptée','(Capture du portail de test et de la session active correspondante dans IP > Hotspot > Active, après connexion d’un compte autorisé. Masquer le nom du compte si nécessaire.)'),
 ('C.10. Refus et révocation','(Capture du refus d’un compte non autorisé, puis de la session de test effectivement terminée après révocation. Joindre le journal corrélé en masquant les données sensibles.)')]
for title,description in captures:
 heading(title,2)
 para('[Insérer ici la capture WinBox réelle.]')
 para(description)
heading('ANNEXE D : DÉMARCHE DE CONFIGURATION ET DE VALIDATION',1)
para('La démarche ci-dessous est un guide de mise en œuvre. Elle ne signifie pas que les changements ont déjà été appliqués au hAP ac².')
table(['Étape','Action','Preuve de validation'],[
 ('1. Sauvegarde','Exporter la configuration et conserver une sauvegarde binaire hors du routeur. Noter la version et le modèle.','Fichiers exportés, date et version consignées.'),
 ('2. Accès de gestion','Confirmer un accès d’administration de secours et limiter l’administration au réseau prévu.','Connexion de gestion testée avant toute modification.'),
 ('3. Réseau local','Vérifier bridge, DHCP, adressage, Wi-Fi et accès Internet selon le besoin du site.','Un client obtient une adresse et atteint la passerelle.'),
 ('4. Certificat et services','Installer un certificat adapté, vérifier TLS, puis désactiver les services inutiles après contrôle de l’accès de remplacement.','Connexion HTTPS/API validée ; services inutiles désactivés.'),
 ('5. RADIUS','Déclarer serveur, secret partagé stocké de manière sûre, ports et délais conformément au serveur choisi.','Test d’authentification positif et négatif observé dans les journaux.'),
 ('6. HotSpot','Créer le serveur et le profil sur le bridge cible ; configurer l’authentification selon l’architecture retenue.','Page de portail accessible depuis un client de test.'),
 ('7. Comptabilité et révocation','Vérifier Start, Interim et Stop si utilisés ; tester la déconnexion et la révocation.','Événements corrélés entre routeur, RADIUS et application.'),
 ('8. Retour arrière','Conserver une procédure de restauration et vérifier le fonctionnement réseau après chaque changement.','Configuration restaurable et tests de connectivité consignés.')])
caption('Tableau D.1. Séquence recommandée avant la recette. Configuration proposée, non présentée comme réalisée.')
heading('ANNEXE E : RÉSULTATS ET LIMITES DES ESSAIS',1)
table(['Environnement / essai','Résultat consigné','Limite d’interprétation'],[
 ('Tests automatisés PostgreSQL','38 tests rapportés comme réussis dans le dossier de phase 4.','Ils valident les composants couverts par ces tests, pas le routeur physique.'),
 ('Tests SQLite','37 réussis et un test ignoré selon le dossier de phase 4.','Le test ignoré ne doit pas être comptabilisé comme réussi.'),
 ('Laboratoire RADIUS','Flux d’authentification et accounting documentés dans le laboratoire.','Ne prouve pas la configuration RADIUS du hAP.'),
 ('Tests physiques du hAP','Non exécutés / non documentés dans les rapports consultés.','Les résultats doivent être ajoutés après une recette réelle.'),
 ('Sécurité du routeur','Certificat manquant sur les services SSL et services Telnet/FTP relevés actifs dans l’audit.','Des actions de durcissement sont préalables à une validation de sécurité.')])
caption('Tableau E.1. Séparation entre résultats logiciels, essais de laboratoire et validation matérielle.')
heading('ANNEXE F : DOSSIER DE PREUVES À ARCHIVER',1)
para('Pour rendre la recette reproductible, archiver les captures d’écran originales, les exports expurgés de secrets, les journaux horodatés, la version du code testé et une fiche décrivant chaque scénario. Masquer les mots de passe, secrets RADIUS, numéros de série, adresses MAC et identifiants personnels avant insertion au mémoire.')
table(['Pièce','Contenu conseillé','Nom de fichier suggéré'],[
 ('F.1','Export RouterOS expurgé et sauvegarde protégée','annexe_F1_export_routeur.rsc'),
 ('F.2','Captures WinBox originales avec date et légendes','annexe_F2_winbox_01.png … 10.png'),
 ('F.3','Journaux d’authentification et accounting expurgés','annexe_F3_journaux_radius.txt'),
 ('F.4','Fiche de recette : préconditions, étapes, résultat attendu et résultat observé','annexe_F4_recette.pdf'),
 ('F.5','Version du code et commandes de test réellement exécutées','annexe_F5_versions_tests.txt')])
caption('Tableau F.1. Inventaire des éléments probants à conserver.')

# Move generated annex block from the end to immediately before the existing table-of-contents heading.
for el in items: anchor._p.addprevious(el)
doc.save(str(out))
print(f'CREATED {out} size={out.stat().st_size} items={len(items)} tables={len(doc.tables)}')



