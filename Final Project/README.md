# A Moment in Time

*A little memory for the road.*

**By Rawisara Chairat, Lamiah Khan and Xiaoxi Xu**  
Cornell Tech, Fall 2026

A nostalgic, interactive photobooth that turns fleeting moments into printed keepsakes, with a little fortune for the journey ahead.

## 1. Project Plan

### Big idea & project pivot

We designed the photobooth for the end of the semester, when students are preparing to go home and say goodbye before winter break. Each session captures three photographs and generates a vintage-inspired thermal ticket with a short fortune and a ticket number.

<img width="600" height="450" alt="Print_Function" src="https://github.com/user-attachments/assets/7c3f6d95-00e5-47ed-929a-783bbe6427e2" />

Our original project, **Orbit**, was a desktop companion with voice-controlled tasks, a focus timer, animated expressions, a camera, a button and a Bluetooth lamp. However, we then had two observations. First, there are no photo booths on Roosevelt Island, despite consistent demand around the holidays for a way to capture moments with friends. Second, the photo booths that do exist across the city are largely undifferentiated: the same frames, the same strips, the same generic templates. There is little variety in theme or point of view. Thus, we shifted to our new project: a small, holiday-themed photobooth designed to be fast, approachable, and distinctive.

The interaction is intentionally simple:
- The user presses a single button.
- The device tracks the user's face and waits until the user is properly framed.
- A countdown begins.
- The user captures three poses.
- A thermal printer produces the photo strip together with a unique fortune generated for that session.
- The fortune is the differentiating element. Every participant receives the same category of object, but no two tickets are identical.
- The stated goal of the project was to bring friends and family together. Based on the showcase results documented in Section 6, we consider that goal met.

### Timeline

| Period | Milestone |
|---|---|
| Late November | Orbit prototyping; LCD, button, camera and audio experiments |
| Dec 1–3 | Photobooth pivot, visual identity and enclosure concepts |
| Dec 4–5 | Ticket design, camera workflow and BLE printer testing |
| Dec 5–6 | Face detection, audio, automatic ticket generation and assembly |
| Dec 6–8 | Showcase testing, photo distribution and documentation |
<img width="700" height="129" alt="Screenshot 2026-12-12 at 7 51 31 PM" src="https://github.com/user-attachments/assets/34ecd28c-68c7-4b20-9aea-be3292e68fa2" />


### Hardware and software

| Component | Role |
|---|---|
| Raspberry Pi 5, microSD, USB-C supply | Main controller and storage |
| USB 1080p webcam | Photograph capture |
| Nokia 5110 (PCD8544) | 84 × 48 monochrome interface |
| SparkFun Qwiic Button | Physical input and LED feedback |
| HUIJUTCHEN MXW01 thermal printer and paper | Physical tickets |
| USB speaker | Music, countdown and shutter |
| House enclosure, jumper wires, solder | Housing and electrical assembly |

Software: Python, OpenCV/YuNet, Pillow, Adafruit PCD8544, Qwiic Button, BlueZ/Bleak/FunPrint, Anthropic API, ALSA/FFmpeg, SSH and Tailscale.

### Fallback plan

Local fortunes replace failed API requests. Photos and generated tickets remain on disk if printing fails or paper runs out. Face-detection timeout returns to idle; silent mode supports noisy settings; Tailscale supports remote access. Preview mode and a tabletop prototype allow testing without printing or a finished enclosure.

## 2. Functioning Project

### User experience

<img width="600" height="382" alt="IMG_4102" src="https://github.com/user-attachments/assets/79c2cfcd-ca2f-4cab-a9c3-c1b34bbe349a" />

One button press starts the experience. The camera waits for a face before the first countdown, captures three photos with audio and LED cues, and generates a ticket. Music pauses during photography and resumes during processing. The system then returns to idle; errors retain the saved images for recovery.

### System architecture

<img width="600" alt="Raspberry Pi system architecture" src="docs/illustrations/system-architecture.png" />

### Application state machine

<img width="600" alt="Photobooth application states" src="docs/illustrations/state-machine.png" />

Long-running ticket generation and printing are separated from the interface so waiting animations can continue.

### Pre-Enclosure Demo: 
https://github.com/user-attachments/assets/53993615-cf30-48e2-bba6-0a3032f9bf3c

## 3. Documentation of Design Process

### Visual identity and ticket design

Firstly, we had to decide on a printer. Thermal printing was chosen for its compact size, inexpensive paper and ink-free operation. Its monochrome limitation became part of the aesthetic. We removed the barcode and QR code, refined stars that extended past the border, retained serif typography, added fortunes and ticket numbers, and shortened the layout to conserve paper. Three landscape photos accommodate groups while retaining the classic photo-strip format.


**Testing Thermal Printer:**

<img width="400" height="533" alt="IMG_2347" src="https://github.com/user-attachments/assets/6244fdfb-03f7-4d8b-8cc7-bfcfbe7969f8" />

&nbsp;

**Ticket Layout and Design:**

<img width="600" alt="Ticket template and illustrative sample" src="docs/illustrations/ticket-layout.png" />

Pillow composes the ticket from a 384 × 1185 px template. Each photo is 336 × 189 px, with x-offset 24, initial y-offset 200 and 7 px gaps. A subtle fortune-text rotation was explored. The printable copy is rotated 180° for bottom-first output; the digital ticket remains upright.


### LCD, button and camera

The Nokia 5110 was reused from Orbit. Its low resolution complements the vintage look. We tested it on Arduino, moved to Raspberry Pi SPI, isolated blank-screen issues with pixel tests (bias 4, contrast 40), and corrected the mounted orientation with software rotation. Static instructions replaced shifting animated text; stars remain animated. The button glows at idle and flashes during countdown.

Fixed initial timing risked capturing before participants were ready. YuNet face detection instead requires a face for 2 seconds (confidence 0.75, temporary loss tolerance 0.5 s, check interval 0.15 s). The first positioning delay is 2 s, timeout 45 s, countdown 3 s and subsequent pose breaks 2 s. Detection gates only the first photo so later poses can be spontaneous. This is face detection, not identity recognition.

<img width="600" alt="Separate LCD preview and saved photograph pipelines" src="docs/illustrations/image-pipeline.png" />

**LCD Screen Testing:**
The original color images are saved without countdown overlays, and LCD rotation does not affect the saved photos.

<img width="600" height="450" alt="IMG_2394" src="https://github.com/user-attachments/assets/951d649f-dc38-42b2-9f69-bb3cbd112cd4" />

&nbsp;

**Fully Connected Circuit:**

<img width="600" height="450" alt="IMG_2393" src="https://github.com/user-attachments/assets/a7d0d74d-3b5f-4009-96ea-f0feb95261ce" />

### Fortunes and sound

The Anthropic API adds short, varied fortunes without sending participant photos. Missing credentials and runtime errors (`ValueError`, `TypeError`) prompted a local text fallback. Example: *Good things take detours.*

Synthetic shutter sounds were replaced with a recorded shutter processed using FFmpeg. Three identical countdown cues lead into a louder shutter. We explored the fuller sound of *Little Fortune Teller* and the warmer mood of *Last Train Home*, choosing a refined winter waltz with piano and strings rather than sharp bells. Music pauses during capture to avoid competing with cues; silent mode disables audio.

https://github.com/user-attachments/assets/c9ee257e-dbfc-483b-8120-8acbd29f3801


### Physical enclosure
We considered a classic suitcase enclosure, a modern box, a fortune-telling design, and a holiday house. We wanted the design to be unique while embracing the warmth and charm of the holiday season, so we ultimately chose the holiday house concept. Its cozy, festive appearance makes the booth feel inviting and memorable, while still keeping the technology simple, compact, and easy to use. However, we kept the "fortune ticket" vibe to our photo booths using the API key, generating different fortunes for our users! Think of it like fortunes for the new year. 

<img width="400" height="471" alt="NBMetadataCache" src="https://github.com/user-attachments/assets/497351ed-08fe-4d4f-87b0-56197f831ee7" />

### Bluetooth and exhibition debugging

Purrint/Bleak experiments encountered cancellation, D-Bus errors, missing devices and connection timeouts. FunPrint provided a standalone printing command. BLE-only controller configuration helped during development, but dual mode returned after restart and intermittent failures persisted at the showcase.

<img width="600" alt="Bluetooth signal strength observed during debugging" src="docs/illustrations/bluetooth-signal.png" />

The MXW01 advertised with RSSI around −20 dBm, yet direct Bleak connection attempts timed out and its device entry sometimes disappeared. This isolated a connection-stage issue, not an image-generation failure. Interference and other connected clients were investigated as possibilities, not proven causes. We saved all files before printing and avoided automatic retries to prevent duplicates.

### Remote access and privacy

Campus network changes made local SSH unreliable; Tailscale provided remote access and `rsync` enabled photo retrieval. We considered a shared Drive folder but preferred ticket-number-based private distribution to avoid exposing other groups’ photos. Chronological session order may not match actual printed ticket numbers.


## 4. Code and Design Archive

### Repository Structure

The following files are present in the repository at the time of documentation. Earlier implementations remain alongside the final application to preserve the development process.

```text
A-Moment-in-Time/
├── docs/
│   └── illustrations/       # Design and system illustrations
├── funprint/                 # Thermal printer software
├── models/                   # Face detection model
├── fortune_booth_music.py    # Final application
├── fortune_booth*.py        # Earlier application iterations
├── *_test.py                # Component testing scripts
├── ticket_generator*.py     # Ticket and fortune generation
├── face_detector.py         # Face readiness logic
├── background_music.py      # Music playback
├── ticket_frame.png         # Ticket design template
├── *.wav                    # Music and sound effects
├── requirements-*.txt       # Python dependencies
├── .gitignore
└── README.md
```

The main entry point is `fortune_booth_music.py`. Earlier implementations are retained for reference and are not required to be run separately.

### Code Guide

#### Final Implementation

The following files support the final photobooth experience.
The main entry point is `fortune_booth_music.py`, which brings
together the camera, LCD, button, face detection, audio,
ticket generation and Bluetooth printing.

| File | Purpose |
|---|---|
| [fortune_booth_music.py](fortune_booth_music.py) | Final integrated application and main entry point |
| [face_detector.py](face_detector.py) | YuNet face detection and user readiness logic |
| [background_music.py](background_music.py) | Background music playback based on application state |
| [ticket_generator.py](ticket_generator.py) | Template-based ticket composition |
| [ticket_generator_ai.py](ticket_generator_ai.py) | AI-generated fortunes and local fallback |
| [ticket_frame.png](ticket_frame.png) | Final graphical ticket template |
| [camera_shutter.wav](camera_shutter.wav) | Camera shutter audio |
| [waiting_music.wav](waiting_music.wav) | Final background music |
| [models/](models/) | Local face detection model |
| [funprint/](funprint/) | Bluetooth thermal printing software |
| [requirements-pi.txt](requirements-pi.txt) | Main application dependencies |
| [requirements-printer.txt](requirements-printer.txt) | Printer environment dependencies |

#### Development History and Experimental Prototypes

Rather than developing the entire system at once, we built
and tested individual features incrementally. Each iteration
helped us evaluate a specific aspect of the experience before
integrating it into the final application.

Earlier implementations are preserved in this repository
to document our development process. They are not separate
applications that users need to run when recreating the
final photobooth.

| File | Development Purpose |
|---|---|
| [camera_preview.py](camera_preview.py) | Tested camera input and live preview functionality |
| [photobooth_test.py](photobooth_test.py) | Explored the initial photobooth interaction |
| [fortune_booth.py](fortune_booth.py) | Developed the early camera-based interaction |
| [fortune_booth_auto.py](fortune_booth_auto.py) | Integrated automatic ticket generation and printing |
| [fortune_booth_sound.py](fortune_booth_sound.py) | Experimented with audio feedback |
| [fortune_booth_shutter.py](fortune_booth_shutter.py) | Explored synthetic camera shutter sounds |
| [fortune_booth_real_shutter.py](fortune_booth_real_shutter.py) | Introduced a recorded shutter sound and refined print orientation |
| [face_detection_test.py](face_detection_test.py) | Independently tested face detection before integration |
| [fortune_booth_face_detection.py](fortune_booth_face_detection.py) | Integrated face readiness into the photo capture experience |
| [generate_music.py](generate_music.py) | Explored different musical compositions and moods |
| [waiting_music_original.wav](waiting_music_original.wav) | Preserved an earlier version of the background music |

These experiments ultimately informed the final integrated
application, `fortune_booth_music.py`. Preserving the earlier
versions allows future developers to understand not only how
the final product works, but also how and why it evolved.

### Hardware Wiring

#### Nokia 5110 (PCD8544)

| LCD signal | Raspberry Pi GPIO | Physical pin |
|---|---|---:|
| VCC | 3.3 V | 1 |
| GND | Ground | 6 |
| CLK | GPIO 11 / SCLK | 23 |
| DIN | GPIO 10 / MOSI | 19 |
| DC | GPIO 25 | 22 |
| CS | GPIO 22 | 15 |
| RST | GPIO 24 | 18 |

The LCD backlight connection should be verified against the physical build before recreating it. Power down the Pi before rewiring.

#### Qwiic Button

| Signal | Pi connection | Physical pin |
|---|---|---:|
| VCC | 3.3 V | 1 or 17 |
| GND | Common ground | Any ground pin |
| SDA | GPIO 2 | 3 |
| SCL | GPIO 3 | 5 |

I²C address: `0x6F`. The webcam and speaker connect over USB; the printer communicates over BLE.

### Physical Assembly

The final enclosure was constructed using a small decorative
wooden holiday house. Rather than building a traditional
photobooth enclosure from scratch, we adapted an existing
structure to accommodate our electronic components while
preserving its warm, festive appearance.

| Component | Assembly |
|---|---|
| Wooden house | Serves as the main enclosure for the photobooth |
| Nokia 5110 LCD | Positioned to allow users to view instructions, countdowns and camera previews |
| Webcam | Positioned toward the user for individual and group photographs |
| Qwiic button | Mounted behind a window opening, allowing users to press it from outside the house |
| Raspberry Pi | Housed inside the enclosure and connected to the electronic components |
| Thermal printer | Positioned to allow printed tickets to be retrieved easily |
| USB speaker | Provides audible music, countdown and shutter feedback |

The bottom of the wooden house was removed to provide access
to the internal components during assembly and maintenance.

When assembling the enclosure, ensure that the camera has
an unobstructed view, the LCD is readable, the button is
securely mounted and the printer has sufficient clearance
for paper output and replacement.

One challenge we encountered was securing the physical button.
Repeated pressing placed pressure on its mounting, highlighting
the need for a stronger internal support structure in future
iterations.

**Final Physical Assembly:**

<img width="400" alt="Completed photobooth enclosure" src="https://github.com/user-attachments/assets/0b2152a7-33a4-46ae-92e8-1701d6ccb39d" />


### Raspberry Pi Setup

The development environment used Python 3.11, OpenCV 5.1.0, Pillow, NumPy, YuNet, the Adafruit PCD8544 library, Qwiic Button library, Anthropic API, FunPrint and ALSA.

Enable SPI and I²C through `sudo raspi-config` under Interface Options. Install system dependencies:

```bash
sudo apt update
sudo apt install -y git python3-venv python3-pip bluez i2c-tools \
  alsa-utils ffmpeg fonts-dejavu-core fonts-dejavu-extra
```

On a new Pi, clone the repository into your Raspberry Pi's home directory and set up the Python environment:

```bash
git clone https://github.com/kmkluaymaii/A-Moment-in-Time.git
cd A-Moment-in-Time
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-pi.txt
```

The requirements files are snapshots of the original environment. If an entry references a local path or a platform-specific package, adjust it for the target Pi rather than assuming the snapshot is portable. A clean installation has not been independently verified for this README.

The YuNet model used during development was stored at `models/face_detection_yunet.onnx`. See [OpenCV Zoo](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet) for upstream model documentation and licensing.

### Printer Setup

FunPrint was installed in a separate environment, and the application expects the executable at `~/printer_test/.venv/bin/funprint`.

```bash
mkdir -p ~/printer_test
cd ~/printer_test
python3 -m venv .venv
source .venv/bin/activate
pip install git+https://github.com/eraldonio/funprint.git
```

See the archived `requirements-printer.txt` for the original environment. Upstream: [FunPrint](https://github.com/eraldonio/funprint).

Printer name: `MXW01`. Original printer address: `48:0F:57:55:02:83`. Change the configured address if using a different device.

The following temporary controller configuration was useful during development. It disables Classic Bluetooth accessories until restored:

```bash
sudo btmgmt power off
sudo btmgmt le on
sudo btmgmt bredr off
sudo btmgmt power on
sudo btmgmt info
bluetoothctl --timeout 15 scan le
```

Wait for discovery to finish before testing FunPrint. This configuration is not a guaranteed fix for the intermittent connection issue.

### Optional AI Configuration

Set the API key locally if using AI-generated fortunes:

```bash
export ANTHROPIC_API_KEY="YOUR_API_KEY"
```

Never commit a real key. A missing or unsuccessful API request should use the local fortune fallback.

### Run the Final Project

```bash
cd ~/A-Moment-in-Time
source .venv/bin/activate

# Preview mode: no physical print
python fortune_booth_music.py

# Full experience
python fortune_booth_music.py --print

# Full experience without audio
python fortune_booth_music.py --print --silent
```

Preview mode allowed repeated testing without wasting paper and does not increment the ticket counter.

### Session Storage and Manual Recovery

```text
fortune_sessions/
└── YYYYMMDD_HHMMSS_microseconds/
    ├── photo_1.jpg
    ├── photo_2.jpg
    ├── photo_3.jpg
    ├── fortune_ticket.png
    └── fortune_ticket_print.png
```

The persistent counter is stored in `next_fortune_number.txt`. The number is reserved before the print attempt, so failures can leave gaps; chronological folder order is not necessarily identical to printed ticket numbering.

If printing fails, verify that no physical ticket was produced before manually retrying the saved printable image:

```bash
~/printer_test/.venv/bin/funprint --mac 48:0F:57:55:02:83 \
  image /path/to/fortune_ticket_print.png
```

### Troubleshooting

| Problem | Check |
|---|---|
| LCD blank | SPI wiring, common ground, reset, bias and contrast |
| LCD upside down | LCD rotation independent of camera rotation |
| Button unavailable | `i2cdetect -y 1` (look for `6f`) |
| Camera unavailable | USB connection and `/dev/video0` |
| Face detection fails | Model path, OpenCV support, lighting and timeout |
| Audio unavailable | `aplay -l`, speaker connection and output device |
| API error | Environment variable and local fallback |
| Printer missing | Power, paper, BLE scan and other connected clients |
| Printer connection timeout | `sudo btmgmt info`, direct Bleak test, Bluetooth logs and `sudo btmon` |
| SSH unavailable | Network connection and Tailscale status |

Useful logs:

```bash
sudo journalctl -u bluetooth -n 80 --no-pager
sudo btmon
```

### Transfer Photographs

Run from the local computer, not the Pi's SSH shell:

```bash
mkdir -p ~/Downloads/A-Moment-in-Time-Photos
rsync -avh --progress \
  pi@YOUR_PI_ADDRESS:~/A-Moment-in-Time/fortune_sessions/ \
  ~/Downloads/A-Moment-in-Time-Photos/
```

Replace `YOUR_PI_ADDRESS` with the IP address or hostname of your Raspberry Pi.

Keep participant photographs and credentials out of the public repository. Verify that `.gitignore` excludes session folders, virtual environments, `.env` files, local logs and runtime ticket counters. Use consented demonstration photos only.

## 5. Testing and Demonstration Video

Throughout development, we tested individual components
before integrating them into the complete photobooth experience.

### Interaction and Photo Capture Demo

This video demonstrates the interactive experience, including
button input, face detection, countdown, photo capture and
ticket generation. The printer was turned off during this
demonstration, so no physical ticket was produced.

https://github.com/user-attachments/assets/8e68808f-8171-45d0-8cc4-e0a117f236e9

### End-to-End Demonstration

This video demonstrates the fully functioning photobooth,
from initiating a session and capturing three photographs
to generating a fortune and printing the physical ticket.

https://github.com/user-attachments/assets/49daca3f-d0eb-46d2-942e-da75fc22a503

### Testing Results

| Test | Result |
|---|---|
| LCD, button and webcam | Pixel rendering, input, previews and saved photographs tested |
| YuNet readiness | Face detection and readiness demonstrated |
| Countdown, shutter and music | Integrated state-dependent audio and visual feedback |
| Ticket generation and fallback | Successfully generated photo strips and fortunes, with local fallbacks during API failures |
| BLE printer | Successfully printed physical tickets, although intermittent Bluetooth connection failures remained |
| Local storage and transfer | Photographs and tickets preserved and retrieved |

Testing with participants allowed us to evaluate both technical functionality and usability in real-world settings. Observing first-time users also highlighted opportunities to provide clearer feedback during photo capture and ticket processing.

### Future Improvements

- Printer readiness checks and more reliable Bluetooth reconnection
- A manual recovery queue for unsuccessful print attempts
- Improved enclosure accessibility and maintenance
- Private digital photo retrieval
- Automatic startup for a standalone photobooth experience

## 6. Our Users! 
We had the most amazing time bringing this project to life, but the experience would not have been nearly as special without all the wonderful friends we made along the way. A Photo Booth is meant to bring people together, and seeing everyone enjoy it made all the hard work worthwhile. Hearing things like “This is my favorite project!” and “Can we take another picture?” reminded us exactly why we built it. Photo booths are supposed to bring people closer, and it was amazing to see it through. Here are some of our favorite memories from IDD Demo Day and Made in MakerLab Day!

<p align="center">
  <img width="48%" alt="Wendy_Test" src="https://github.com/user-attachments/assets/8a60af8f-7a46-41e8-98ab-264bc193a818" />
  <img width="48%" alt="output_test" src="https://github.com/user-attachments/assets/4b3ac0a7-33ed-4606-8225-d96b3ace20f1" />
</p>

<p align="center">
  <img width="48%" alt="fun_test" src="https://github.com/user-attachments/assets/40cd9762-9a14-475d-82dd-62c60431e16a" />
  <img width="48%" alt="Group_test" src="https://github.com/user-attachments/assets/964c5592-c67a-4012-a221-d059bcdb9755" />
</p>

<p align="center">
  <img width="35%" alt="Device_Image" src="https://github.com/user-attachments/assets/0b2152a7-33a4-46ae-92e8-1701d6ccb39d" />
  <img width="48%" alt="Photobooth memories" src="https://github.com/user-attachments/assets/8d5049ae-d8b5-4f89-9a83-7812ecf05f45" />
</p>

### Our Favorite Little User of the Day! ♡

One of the sweetest moments of the day was seeing our
youngest visitor enjoy the photobooth. A little reminder
that making memories is for everyone, no matter their age!

https://github.com/user-attachments/assets/059eb3e3-6470-4941-ac22-084c4b23ec38


## 7. Final Reflection

The project combined physical computing, software, graphic design, sound and storytelling. Iterating on readiness, typography, sound and physical form taught us that interaction quality depends on small details as much as technical functionality. Real-world Bluetooth and API failures also reinforced the importance of graceful fallbacks. Rather than simply giving participants a photograph, we wanted to give them a little memory for the road. 
