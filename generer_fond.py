import json
import random
import requests
import textwrap
from datetime import datetime, timedelta
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter

# 1. Récupérer la date du jour (ajustée sur l'heure française UTC+1)
maintenant = datetime.utcnow() + timedelta(hours=1)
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

# En-tête pour les requêtes web
headers = {"User-Agent": "FondEcranCultureBot/1.0 (https://github.com) Python/Requests"}

# 4. Récupérer un fait historique du jour via Wikipédia FR (avec ":" au lieu de "—")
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
            fait_historique = f"{choix['year']} : {choix['text']}"
            print("Fait historique trouvé :", fait_historique)
except Exception as e:
    print("Exception Wikipedia :", e)

# 5. Télécharger une œuvre d'art en Haute Définition (Cleveland Museum of Art)
img = None
themes_art = ["Monet", "Van Gogh", "landscape", "Impressionism", "painting", "watercolor", "Renoir", "Degas", "Cezanne"]
recherche_art = random.choice(themes_art)

try:
    url_cma = "".join(["https://", "openaccess-api.clevelandart.", "org", "/api/artworks/"])
    params = {
        "q": recherche_art,
        "has_image": 1,
        "cc0": 1,
        "limit": 30
    }
    rep_art = requests.get(url_cma, params=params, headers=headers, timeout=15)
    oeuvres = rep_art.json().get("data", [])
    random.shuffle(oeuvres)
    
    for oeuvre in oeuvres:
        img_url = oeuvre.get("images", {}).get("print", {}).get("url") or oeuvre.get("images", {}).get("web", {}).get("url")
        if img_url:
            res_img = requests.get(img_url, headers=headers, timeout=20)
            if res_img.status_code == 200:
                img = Image.open(BytesIO(res_img.content))
                artiste = oeuvre.get("creators", [{}])[0].get("description", "Artiste inconnu") if oeuvre.get("creators") else "Artiste inconnu"
                print(f"Œuvre HD téléchargée : {oeuvre.get('title')} — {artiste}")
                break
except Exception as e:
    print("Exception Musée :", e)

if img is None:
    print("ATTENTION : Bascule sur tableau.jpg local")
    img = Image.open("tableau.jpg")

# 6. Mise en page au pixel près pour écran FHD+ (1080 x 2340)
LARGEUR, HAUTEUR = 1080, 2340
img = ImageOps.exif_transpose(img).convert("RGBA")
img = ImageOps.fit(img, (LARGEUR, HAUTEUR), method=Image.Resampling.LANCZOS)

degrade = Image.new("RGBA", img.size, (0, 0, 0, 0))
draw_deg = ImageDraw.Draw(degrade)
debut_deg = 1100
for y in range(debut_deg, HAUTEUR):
    alpha = int(210 * ((y - debut_deg) / (HAUTEUR - debut_deg)) ** 1.3)
    draw_deg.line([(0, y), (LARGEUR, y)], fill=(0, 0, 0, alpha))
img = Image.alpha_composite(img, degrade)

# Polices ajustées
police_mot = ImageFont.truetype("police_gras.ttf", 82)
police_typo = ImageFont.truetype("police_italique.ttf", 44)
police_def = ImageFont.truetype("police_normale.ttf", 40)
police_jour = ImageFont.truetype("police_italique.ttf", 60)      # Agrandi (60px)
police_exposant = ImageFont.truetype("police_italique.ttf", 26)  # Proportionnel au 60px
police_mois = ImageFont.truetype("police_italique.ttf", 35)      # Agrandi (35px)
police_info = ImageFont.truetype("police_normale.ttf", 34)       # Agrandi (34px)

def dessiner_mot_ombre(base_img, position, texte, font):
    calque_ombre = Image.new("RGBA", base_img.size, (0, 0, 0, 0))
    draw_ombre = ImageDraw.Draw(calque_ombre)
    draw_ombre.text((position[0] + 4, position[1] + 4), texte, font=font, fill=(0, 0, 0, 175), anchor="ls")
    calque_ombre = calque_ombre.filter(ImageFilter.GaussianBlur(radius=4))
    resultat = Image.alpha_composite(base_img, calque_ombre)
    draw_net = ImageDraw.Draw(resultat)
    draw_net.text(position, texte, font=font, fill=(255, 255, 255, 255), anchor="ls")
    return resultat

marge_gauche = 90
y_mot = 1510

# Mot + typologie
img = dessiner_mot_ombre(img, (marge_gauche, y_mot), mot_du_jour["mot"], police_mot)
draw = ImageDraw.Draw(img)

largeur_mot = draw.textlength(mot_du_jour["mot"], font=police_mot)
draw.text((marge_gauche + largeur_mot + 22, y_mot), mot_du_jour["typo"], font=police_typo, fill=(200, 200, 200, 220), anchor="ls")

# Définition (espace réduit sous le mot : +38px)
lignes_def = textwrap.wrap(mot_du_jour["def"], width=40)
y_texte = y_mot + 38
for ligne in lignes_def:
    draw.text((marge_gauche, y_texte), ligne, font=police_def, fill=(235, 235, 235, 245))
    y_texte += 50

# Trait de séparation discret
y_trait = y_texte + 35
draw.line([(marge_gauche, y_trait), (marge_gauche + 220, y_trait)], fill=(255, 255, 255, 110), width=2)

# Sous le trait : 1. Le chiffre du jour (60px), exposant ("er") et mois (35px)
y_date = y_trait + 72
x_curseur = marge_gauche

draw.text((x_curseur, y_date), jour_chiffre, font=police_jour, fill=(230, 230, 230, 245), anchor="ls")
x_curseur += draw.textlength(jour_chiffre, font=police_jour)

if exposant_jour:
    draw.text((x_curseur + 3, y_date - 23), exposant_jour, font=police_exposant, fill=(215, 215, 215, 230), anchor="ls")
    x_curseur += draw.textlength(exposant_jour, font=police_exposant) + 5

draw.text((x_curseur + 12, y_date), mois_str, font=police_mois, fill=(185, 185, 185, 215), anchor="ls")

# 2. Le fait historique (34px, largeur ajustée à 46 caractères)
y_info = y_date + 42
if fait_historique:
    lignes_fait = textwrap.wrap(fait_historique, width=46)
    for ligne in lignes_fait:
        draw.text((marge_gauche, y_info), ligne, font=police_info, fill=(215, 215, 215, 240))
        y_info += 42
    y_info += 8

# 3. L'anniversaire
if anniversaire:
    draw.text((marge_gauche, y_info), f"•  Anniversaire : {anniversaire}", font=police_info, fill=(235, 235, 235, 245))

# Sauvegarde nette
img.convert("RGB").save("fond_du_jour.jpg", quality=100, subsampling=0)
print("Fond d'écran 1080x2340 mis à jour avec succès !")
