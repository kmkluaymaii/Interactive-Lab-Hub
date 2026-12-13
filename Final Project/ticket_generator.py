import argparse
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageEnhance

BASE = Path(__file__).resolve().parent
FRAME = BASE / 'ticket_frame.png'
WIDTH, HEIGHT = 384, 1185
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


def generate_ticket(session, number=1, fortune='Good things take detours.'):
    session = Path(session)
    if not fortune.strip() or number < 1:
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
    f, lines, heights = fortune_lines(draw, fortune)
    y = 853 + (68 - sum(heights) - 5*(len(lines)-1))//2
    for line, h in zip(lines, heights):
        center(draw, line, y, f)
        y += h+5
    output = session / 'fortune_ticket.png'
    ticket.save(output)
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Create a ticket PNG only; never print.')
    parser.add_argument('session', type=Path, help='Folder with photo_1.jpg through photo_3.jpg')
    parser.add_argument('--number', type=int, default=1)
    parser.add_argument('--fortune', default='Good things take detours.')
    args = parser.parse_args()
    output = generate_ticket(args.session, args.number, args.fortune)
    print(f'Ticket saved: {output.resolve()}')
    print(f'{WIDTH} x {HEIGHT} pixels, 1-bit black and white. Nothing printed.')

