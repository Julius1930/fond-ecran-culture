import json
import random
import requests
import textwrap
from datetime import datetime
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter

# 1. Récupérer la date du jour
maintenant = datetime.now()
cle_anniv = maintenant.strftime("%m-%d")
mois_fr = ["", "janvier", "février", "mars", "avril", "mai", "juin", 
           "juillet", "août", "septembre", "octobre", "novembre", "décembre"]

jour_chiffre = str(maintenant.day)
exposant_jour = "er" if maintenant.day == 1 else ""
mois_str = mois_fr[maintenant.month]

# 2. Charger l'anniversaire du jour
with open("anniversaires.json", "r", encoding="utf-8") as f:
    annivs = json.load(f)
anniversaire = annivs.get(cle_anniv, "")

# 3. Choisir un mot soutenu selon le jour de l'année
with open("mots.json", "r", encoding="utf-8") as f:
    liste_mots = json.load(f)
index_mot = maintenant.timetuple().tm_yday % len(liste_mots)
mot_du_jour = liste_mots[index_mot]

# En-tête indispensable pour Wikimedia / Wikipedia
headers = {"User-Agent": "FondEcranCultureBot/1.0 (https://github.com) Python/Requests"}

# 4. Récupérer un fait historique du jour via Wikipédia FR (URL protégée contre le raccourcissement)
fait_historique = ""
try:
    url_wiki = "".join([
        "https://", "fr.wikipedia.", "org",
        "/api/rest_v1/feed/onthisday/events/",
        f"{maintenant.month}/{maintenant.day}"
    ])
    rep_wiki = requests.get(url_wiki, headers=headers, timeout=10)
    if rep_wiki.status_code == 200:
        evenements = [e for e in rep_wiki.json().get("events", []) if len(e.get("text", "")) < 95]
        if evenements:
            choix = random.choice(evenements)
            fait_historique = f"{choix['year']} — {choix['text']}"
            print("Fait historique trouvé :", fait_historique)
    else:
        print("Code erreur Wikipedia :", rep_wiki.status_code)
except Exception as e:
    print("Exception Wikipedia :", e)

# 5. Télécharger une œuvre d'art libre de droit (Wikimedia Commons + Met Museum)
img = None
mots_cles_art = ["Claude Monet painting", "Vincent van Gogh painting", "oil on canvas Louvre", "19th century landscape painting", "Impressionism painting"]
recherche = random.choice(mots_cles_art)

try:
    url_commons = "".join(["https://", "commons.wikimedia.", "org", "/w/api.php"])
    params = {
        "action": "query",
        "generator": "search",
        "gsrsearch": f"filetype:bitmap {recherche}",
        "gsrnamespace": 6,
        "gsrlimit": 30,
        "prop": "imageinfo",
        "iiprop": "url",
        "iiurlwidth": 1200,
        "format": "json"
    }
    rep_art = requests.get(url_commons, params=params, headers=headers, timeout=15).json()
    pages = list(rep_art.get("query", {}).get("pages", {}).values())
    random.shuffle(pages)
    
    for p in pages:
        info = p.get("imageinfo", [{}])[0]
        img_url = info.get("thumburl") or info.get("url")
        if img_url:
            img_data = requests.get(img_url, headers=headers, timeout=15).content
            img = Image.open(BytesIO(img_data))
            print("Œuvre téléchargée avec succès :", p.get("title"))
            break
except Exception as e:
    print("Exception Wikimedia Commons :", e)

# Secours 1 : API du Met Museum (avec URL protégée)
if img is None:
    try:
        base_met = "".join(["https://", "collectionapi.metmuseum.", "org", "/public/collection/v1"])
        ids = requests.get(f"{base_met}/search?hasImages=true&isPublicDomain=true&q=painting", timeout=10).json().get("objectIDs", [])
        if ids:
            random.shuffle(ids)
            for obj_id in ids[:10]:
                obj = requests.get(f"{base_met}/objects/{obj_id}", timeout=10).json()
                img_url = obj.get("primaryImageSmall") or obj.get("primaryImage")
                if img_url:
                    img = Image.open(BytesIO(requests.get(img_url, timeout=15).content))
                    print("Œuvre Met Museum téléchargée :", obj.get("title"))
                    break
    except Exception as e:
        print("Exception Met Museum :", e)

# Secours 2 : Image locale
if img is None:
    print("ATTENTION : Bascule sur tableau.jpg local")
    img = Image.open("tableau.jpg")


# 6. Mise en page (1080x2340)
img = ImageOps.exif_transpose(img).convert("RGBA")
img = ImageOps.fit(img, (1080, 2340), method=Image.Resampling.LANCZOS)

degrade = Image.new("RGBA", img.size, (0, 0, 0, 0))
draw_deg = ImageDraw.Draw(degrade)
for y in range(1100, 2340):
    alpha = int(210 * ((y - 1100) / (2340 - 1100)) ** 1.3)
    draw_deg.line([(0, y), (1080, y)], fill=(0, 0, 0, alpha))
img = Image.alpha_composite(img, degrade)

# Polices
police_mot = ImageFont.truetype("police_gras.ttf", 82)
police_typo = ImageFont.truetype("police_italique.ttf", 44)
police_def = ImageFont.truetype("police_normale.ttf", 40)
police_jour = ImageFont.truetype("police_italique.ttf", 48)
police_exposant = ImageFont.truetype("police_italique.ttf", 22)
police_mois = ImageFont.truetype("police_italique.ttf", 28)
police_info = ImageFont.truetype("police_normale.ttf", 30)

def dessiner_mot_ombre(base_img, position, texte, font):
    calque_ombre = Image.new("RGBA", base_img.size, (0, 0, 0, 0))
    draw_ombre = ImageDraw.Draw(calque_ombre)
    draw_ombre.text((position[0] + 4, position[1] + 4), texte, font=font, fill=(0, 0, 0, 170), anchor="ls")
    calque_ombre = calque_ombre.filter(ImageFilter.GaussianBlur(radius=4))
    resultat = Image.alpha_composite(base_img, calque_ombre)
    draw_net = ImageDraw.Draw(resultat)
    draw_net.text(position, texte, font=font, fill=(255, 255, 255, 255), anchor="ls")
    return resultat

marge_gauche = 90
y_mot = 1520

# Mot + typologie
img = dessiner_mot_ombre(img, (marge_gauche, y_mot), mot_du_jour["mot"], police_mot)
draw = ImageDraw.Draw(img)

largeur_mot = draw.textlength(mot_du_jour["mot"], font=police_mot)
draw.text((marge_gauche + largeur_mot + 22, y_mot), mot_du_jour["typo"], font=police_typo, fill=(200, 200, 200, 220), anchor="ls")

# Définition
lignes_def = textwrap.wrap(mot_du_jour["def"], width=40)
y_texte = y_mot + 55
for ligne in lignes_def:
    draw.text((marge_gauche, y_texte), ligne, font=police_def, fill=(235, 235, 235, 245))
    y_texte += 52

# Trait de séparation discret
y_trait = y_texte + 35
draw.line([(marge_gauche, y_trait), (marge_gauche + 220, y_trait)], fill=(255, 255, 255, 110), width=2)

# Sous le trait : 1. Le chiffre du jour, exposant et mois
y_date = y_trait + 62
x_curseur = marge_gauche

draw.text((x_curseur, y_date), jour_chiffre, font=police_jour, fill=(225, 225, 225, 240), anchor="ls")
x_curseur += draw.textlength(jour_chiffre, font=police_jour)

if exposant_jour:
    draw.text((x_curseur + 2, y_date - 18), exposant_jour, font=police_exposant, fill=(210, 210, 210, 225), anchor="ls")
    x_curseur += draw.textlength(exposant_jour, font=police_exposant) + 4

draw.text((x_curseur + 10, y_date), mois_str, font=police_mois, fill=(180, 180, 180, 210), anchor="ls")

# 2. Le fait historique (Wikipédia)
y_info = y_date + 40
if fait_historique:
    lignes_fait = textwrap.wrap(fait_historique, width=52)
    for ligne in lignes_fait:
        draw.text((marge_gauche, y_info), ligne, font=police_info, fill=(210, 210, 210, 235))
        y_info += 38
    y_info += 8

# 3. L'anniversaire
if anniversaire:
    draw.text((marge_gauche, y_info), f"•  Anniversaire : {anniversaire}", font=police_info, fill=(235, 235, 235, 245))

img.convert("RGB").save("fond_du_jour.jpg", quality=95)
print("Fond d'écran quotidien généré avec succès !")
