from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor
from pathlib import Path

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)

navy = RGBColor(18, 41, 73)
blue = RGBColor(39, 102, 199)
teal = RGBColor(35, 144, 153)
light = RGBColor(245, 247, 250)

slides = [
    ("AI-Powered Review Discovery Engine", "Using user feedback to improve music discovery and reduce repetitive listening"),
    ("Discovery is still too repetitive", "Users rely on familiar playlists and artists, while recommendations often reinforce past behavior instead of enabling meaningful discovery."),
    ("A large opportunity in repeat-listener behavior", "A significant share of listening still comes from known content, creating a clear growth opportunity for better discovery experiences."),
    ("AI turns review data into product insight", "App Store, Play Store, Reddit, and community feedback were analyzed to uncover recurring themes about frustration, behavior, and unmet needs."),
    ("Users want discovery without effort", "Reviews highlight repetitive recommendations, weak novelty, and a desire for mood- and context-based discovery."),
    ("Focus segment: habit-driven repeat listeners", "Frequent listeners who rely on saved playlists and familiar artists but still want to discover new music."),
    ("Validating the insight through interviews", "5–6 interviews will validate whether this segment experiences the same friction and would value a better discovery experience."),
    ("The core problem", "Current recommendations over-index on familiarity and do not support intentional discovery beyond users' comfort zone."),
    ("AI-native MVP: Discovery Coach", "An AI assistant that suggests new music based on mood, context, and taste, helping users explore beyond familiar artists."),
    ("Why AI matters", "Traditional systems rely on past behavior; AI can better understand intent, context, and user preferences to create a more satisfying discovery experience."),
]

for idx, (title, subtitle) in enumerate(slides, start=1):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = light

    bar = slide.shapes.add_shape(1, Inches(0.6), Inches(0.35), Inches(12.1), Inches(0.45))
    bar.fill.solid()
    bar.fill.fore_color.rgb = navy
    bar.line.color.rgb = navy

    title_box = slide.shapes.add_textbox(Inches(0.85), Inches(0.45), Inches(11.7), Inches(0.8))
    tf = title_box.text_frame
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(24)
    p.font.bold = True
    p.font.color.rgb = RGBColor(255, 255, 255)
    p.alignment = PP_ALIGN.LEFT

    body_box = slide.shapes.add_textbox(Inches(0.85), Inches(1.55), Inches(11.4), Inches(3.8))
    tf2 = body_box.text_frame
    tf2.word_wrap = True
    p2 = tf2.paragraphs[0]
    p2.text = subtitle
    p2.font.size = Pt(22)
    p2.font.color.rgb = navy
    p2.alignment = PP_ALIGN.LEFT

    if idx == 1:
        circ = slide.shapes.add_shape(1, Inches(9.6), Inches(1.7), Inches(2.2), Inches(2.2))
        circ.fill.solid()
        circ.fill.fore_color.rgb = blue
        circ.line.color.rgb = blue
        tx = slide.shapes.add_textbox(Inches(9.9), Inches(2.0), Inches(1.6), Inches(1.2))
        t = tx.text_frame
        p = t.paragraphs[0]
        p.text = 'AI'
        p.font.size = Pt(24)
        p.font.bold = True
        p.font.color.rgb = RGBColor(255, 255, 255)
        p.alignment = PP_ALIGN.CENTER

    if idx == 9:
        box = slide.shapes.add_shape(1, Inches(8.2), Inches(2.2), Inches(3.4), Inches(2.2))
        box.fill.solid()
        box.fill.fore_color.rgb = teal
        box.line.color.rgb = teal
        tx = slide.shapes.add_textbox(Inches(8.4), Inches(2.5), Inches(3.0), Inches(1.5))
        t = tx.text_frame
        p = t.paragraphs[0]
        p.text = 'Mood\nContext\nTaste'
        p.font.size = Pt(18)
        p.font.bold = True
        p.font.color.rgb = RGBColor(255, 255, 255)
        p.alignment = PP_ALIGN.CENTER

out_path = Path('Spotify_Discovery_Deck.pptx')
out_path.unlink(missing_ok=True)
prs.save(out_path)
print(f'Created {out_path.resolve()}')
