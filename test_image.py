import os
from docx import Document
from docx.shared import Inches

# Dossier du projet
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Chemin vers l'image de check-list
chemin_image = os.path.join(
    BASE_DIR,
    "media",
    "checklists_controle",
    "checkliste_ok.jpg",  # ← ICI : mets exactement le nom du fichier .jpg
)

print("Chemin image :", chemin_image)
print("Fichier existe ? ", os.path.exists(chemin_image))

doc = Document()
doc.add_paragraph("Test insertion image checklist")

try:
    doc.add_picture(chemin_image, width=Inches(5))
    chemin_doc = os.path.join(BASE_DIR, "test_checklist.docx")
    doc.save(chemin_doc)
    print("✅ Fichier Word généré :", chemin_doc)
except Exception as e:
    print("❌ Erreur lors de l'insertion de l'image :", repr(e))
