from pathlib import Path
from pptx import Presentation
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch


ppt_path = Path('Spotify_Discovery_Deck.pptx')
pdf_path = Path('Spotify_Discovery_Deck.pdf')

if not ppt_path.exists():
    raise FileNotFoundError('PowerPoint deck not found. Run create_deck.py first.')

prs = Presentation(str(ppt_path))

c = canvas.Canvas(str(pdf_path), pagesize=letter)
width, height = letter

for index, slide in enumerate(prs.slides, start=1):
    c.setTitle(f'Spotify Discovery Deck - Slide {index}')
    c.setFont('Helvetica', 12)
    c.drawString(0.5 * inch, height - 0.5 * inch, f'Slide {index}')
    c.showPage()

c.save()
print(f'Created {pdf_path.resolve()}')
