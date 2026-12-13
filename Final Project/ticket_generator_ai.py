import argparse
import os
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageEnhance

BASE = Path(__file__).resolve().parent
FRAME = BASE / 'ticket_frame.png'
WIDTH, HEIGHT = 384, 1185
FORTUNE_ANGLE = 1.7  # Positive = counterclockwise
PHOTO_X, PHOTO_Y = 24, 200
PHOTO_W, PHOTO_H, GAP = 336, 189, 7
FONT_DIR = Path('/usr/share/fonts/truetype/dejavu')


def font(name, size):
    for candidate in (name, 'DejaVuSerif.ttf', 'DejaVuSans-Bold.ttf'):
        try:
            return ImageFont.truetype(str(FONT_DIR / candidate), size)
        except OSError:
            continue
    return ImageFont.load_default()


def center(draw, text, y, f):
    box = draw.textbbox((0, 0), text, font=f)
    x = (WIDTH - (box[2] - box[0])) // 2 - box[0]
    draw.text((x, y - box[1]), text, font=f, fill=0)


def photo_for_print(path):
    with Image.open(path) as source:
        photo = ImageOps.exif_transpose(source).convert('L')
    # Preserve the entire photo, including heads at the edges.
    photo = ImageOps.contain(photo, (PHOTO_W, PHOTO_H), Image.Resampling.LANCZOS)
    photo = ImageOps.autocontrast(photo, cutoff=1)
    photo = ImageEnhance.Brightness(photo).enhance(1.08)
    photo = ImageEnhance.Contrast(photo).enhance(1.10)
    photo = photo.convert('1', dither=Image.Dither.FLOYDSTEINBERG)
    tile = Image.new('1', (PHOTO_W, PHOTO_H), 1)
    tile.paste(photo, ((PHOTO_W-photo.width)//2, (PHOTO_H-photo.height)//2))
    return tile


def fortune_lines(draw, message):
    # Fit the message inside the envelope card, not over its edges.
    for size in range(29, 11, -1):
        f = font('DejaVuSerif-Italic.ttf', size)
        lines, line = [], ''
        for word in message.split():
            test = (line + ' ' + word).strip()
            if draw.textlength(test, font=f) <= 194:
                line = test
            else:
                if line:
                    lines.append(line)
                line = word
        if line:
            lines.append(line)
        if 1 <= len(lines) <= 3 and all(draw.textlength(s, font=f) <= 194 for s in lines):
            boxes = [draw.textbbox((0, 0), s, font=f) for s in lines]
            heights = [b[3]-b[1] for b in boxes]
            if sum(heights) + 5*(len(lines)-1) <= 61:
                return f, lines, heights
    raise ValueError('Fortune is too long for the ticket. Use a short sentence.')


# AI generates only the fortune, never the artwork or photographs.
FALLBACK_FORTUNES = [
    'Good things take detours.',
    'May your next stop feel like home.',
    'Joy may find you unexpectedly.',
    'The long way holds little wonders.',
    'Leave room for lovely surprises.',
    'Beautiful things are still unfolding.',
    'New roads hold familiar warmth.',
]


def generate_fortune():
    try:
        import anthropic
        client = anthropic.Anthropic(timeout=8.0, max_retries=0)
        response = client.messages.create(
            model=os.getenv('ANTHROPIC_MODEL', 'claude-haiku-5-5'),
            max_tokens=80,
            messages=[{'role': 'user', 'content': (
                'Write one original, warm, poetic New Year fortune for '
                'a nostalgic winter train ticket called A Moment in Time. '
                'The reader is finishing a semester and entering 2027. '
                'Use 4 to 8 words, at most 55 characters, plain English. '
                'Make it gentle, hopeful and timeless, like Good things '
                'take detours. Avoid guarantees, scary predictions, '
                'emojis, headings and quotation marks. Return only the fortune.'
            )}],
        )
        message = ' '.join(
            block.text for block in response.content if block.type == 'text'
        )
        message = ' '.join(message.split()).strip('"“”')
        if not message or len(message) > 55 or not 4 <= len(message.split()) <= 8:
            raise ValueError('Unexpected fortune length')
        fortune_lines(ImageDraw.Draw(Image.new('1', (WIDTH, HEIGHT), 1)), message)
        print('Claude fortune:', message)
        return message
    except Exception as exc:
        # Never print credentials or full API error details.
        message = random.choice(FALLBACK_FORTUNES)
        print(f'Using local fortune ({type(exc).__name__}): {message}')
        return message


def generate_ticket(session, number=1, fortune=None):
    session = Path(session)
    if number < 1 or (fortune is not None and not fortune.strip()):
        raise ValueError('Enter a nonempty fortune and a positive number.')
    paths = [session / f'photo_{i}.jpg' for i in range(1, 4)]
    for path in paths:
        if not path.is_file():
            raise FileNotFoundError(path)
    with Image.open(FRAME) as source:
        ticket = source.convert('1')
    if ticket.size != (WIDTH, HEIGHT):
        raise ValueError('Unexpected ticket_frame.png dimensions.')
    mask = Image.new('1', (PHOTO_W, PHOTO_H), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, PHOTO_W-1, PHOTO_H-1), radius=11, fill=1)
    for i, path in enumerate(paths):
        y = PHOTO_Y + i*(PHOTO_H+GAP)
        ticket.paste(photo_for_print(path), (PHOTO_X, y), mask)
    draw = ImageDraw.Draw(ticket)
    label = f'YOUR FORTUNE  /  NO. {number:03d}'
    for size in range(14, 7, -1):
        f = font('DejaVuSerif-Bold.ttf', size)
        if draw.textlength(label, font=f) <= 228:
            break
    center(draw, label, 797, f)
    if fortune is None:
        fortune = generate_fortune()
    f, lines, heights = fortune_lines(draw, fortune)
    y = 853 + (68 - sum(heights) - 5*(len(lines)-1))//2
    # Rotate only the fortune lettering, not the card or other artwork.
    # Pillow uses positive angles for counterclockwise rotation.
    ink = Image.new('L', (WIDTH, HEIGHT), 0)
    ink_draw = ImageDraw.Draw(ink)
    for line, h in zip(lines, heights):
        box = ink_draw.textbbox((0, 0), line, font=f)
        x = (WIDTH - (box[2] - box[0])) // 2 - box[0]
        ink_draw.text((x, y - box[1]), line, font=f, fill=255)
        y += h+5
    ink = ink.rotate(FORTUNE_ANGLE, resample=Image.Resampling.BICUBIC,
                     center=(WIDTH / 2, 887), fillcolor=0)
    ticket.paste(0, (0, 0), ink.point(lambda v: 255 if v >= 128 else 0).convert('1'))
    output = session / 'fortune_ticket.png'
    ticket.save(output)
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Create a ticket PNG only; never print.')
    parser.add_argument('session', type=Path, help='Folder with photo_1.jpg through photo_3.jpg')
    parser.add_argument('--number', type=int, default=1)
    parser.add_argument('--fortune', default=None, help='Override AI with a manual fortune')
    args = parser.parse_args()
    output = generate_ticket(args.session, args.number, args.fortune)
    print(f'Ticket saved: {output.resolve()}')
    print(f'{WIDTH} x {HEIGHT} pixels, 1-bit black and white. Nothing printed.')
