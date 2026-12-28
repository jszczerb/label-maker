# rebuild_prompt: Label Printer 1.0.1

Build "Label Printer", a web app that designs labels and prints them on a Dymo LabelWriter 450 Duo. One Ubuntu computer (24.04 or later) has the printer on USB and serves the page to every computer and phone on the home network. It must work with the internet down once installed. The finished work is a source folder with tests, an installer and documentation.

## Ground rules

- Python standard library web server plus Pillow from Ubuntu's `python3-pil`. Printing goes through CUPS and Ubuntu's `printer-driver-dymo`. The page is plain HTML, CSS and JavaScript with no build step and nothing loaded from the internet.
- Bundle everything else: the segno library for QR codes, and the typefaces (Liberation Sans, Serif and Mono, Roboto Condensed, Montserrat, Bebas Neue, Comfortaa, Roboto Slab, Dancing Script, with DejaVu Sans to fall back on). Use only fonts whose license allows bundling, and include their notices.
- The code is MIT licensed. Put no personal details, hostnames, addresses or keys in the code or documents.
- Write everything on the page in plain words. No jargon, and say what to do next when something fails.

## Printer facts, from Dymo's driver source and PPD files

- The Duo is two printers. "DYMO LabelWriter 450 DUO Label" uses `lw450dl.ppd` and filter `raster2dymolw`: 300 dpi, 672-dot head. "DYMO LabelWriter 450 DUO Tape" uses `lw450dt.ppd` and `raster2dymolm`: 180 dpi, 128-dot head. The PPDs come from `/usr/lib/cups/driver/dymo cat dymo:0/cups/model/NAME`.
- Page sizes are PaperDimension and print areas are ImageableArea in those PPDs, in points measured from the bottom left. The raster the filter wants covers only the print area. For example 30256 is 166.56 by 288 points, and its print area is 665 by 1112 dots.
- The first line of raster is the edge that leaves the printer first.
- The label filter reads the label length from PageSize in the raster header. cupsMediaType 1 means a continuous roll.
- The tape filter reads the width code from cupsMediaType: 0, 1, 2, 3, 4 for 6, 9, 12, 19, 24 mm. Print areas are 36, 50, 64, 100 and 128 dots wide. It centers the line on the head by whole bytes, so always send the full 128 dots with the image centered.
- The tape side adds 75 blank dots at each end and prints at least 133 dots. DymoTapeColor (0 to 12) sets the heat for the cassette color.
- Neither filter makes copies, so repeat the page in the raster.
- Leave DymoPrintQuality at Text. Graphics expects 300 by 600 raster.
- The label printer can't sense which roll is loaded.

## Catalog

`tools/build_catalog.py` reads sizes and print areas from the PPDs and joins them to a hand-kept table of part numbers, names, groups, colors, labels per roll, shapes, notes and other part numbers. The result is `catalog.json`: 75 labels and 56 D1 tapes. Groups: Address, Shipping, Multi-purpose, Barcode and library, File folders, Badges and cards, Price tags, Round and media, Postage, Continuous, Durable, and tapes by width. `docs/LABELS.md` is generated from it, with sources.

Shapes: rounded rectangles, circles (30854, 30886, 14681), two across (30253, 30277, 30333, 30339), four up (30335), barbell jewelry tags with four printable ends (30299), rat-tail price tags where only the head prints (30373), and long rolls (30270). Mark estimated spacing as an estimate. Show Durable items with a warning, because Dymo advises against them on the 450 Duo. Custom sizes: rectangle, round or long roll, 10 to 62 mm wide.

## Drawing

- One function draws a design at the printer's resolution, and both the preview and the print use its result. The print is that bitmap, turned to the printer's direction and cropped to the print area.
- A design is `{media: {id} or {custom}, length_mm, rot, same, panels: [{valign, items}]}`. Items are text (text, font, bold, italic, align, size "fit" or points, rel, wrap, spacing, dx, dy) or codes (kind, data, pos, size, show, dx, dy). dx and dy are millimeters.
- "Fit" finds the biggest size at which every line fits, by binary search. On round labels every line has to fit inside the circle. Tape and long rolls grow to the length the text needs, unless a length is set.
- Codes sit left, right, above or below the text, with whole dots per module and a quiet gap. Code 128 (switching between sets B and C), Code 39, EAN-13 and UPC-A are written from scratch, with clear messages for bad input.
- Draw in gray and cut at half to get pure black and white.
- Dots outside the label or print area are "lost". They show in red, the page says "This doesn't fit. The red part won't print.", and they are never sent.
- Also warn about overlapping items, very small text, very fine codes, white-ink codes, and characters no bundled font has.

## Printing

- Write uncompressed CUPS raster (sync `3SaR`, 1796-byte header, 1 bit black) and send it with `lp -o document-format=application/vnd.cups-raster`, so nothing rescales it.
- Find the printers by make and model through `lpstat -e` and `lpoptions -p`. Allow choosing by hand.
- Turn CUPS and Dymo status words into plain sentences. Follow the job and offer Cancel when the printer isn't answering.
- Practice printer: run the raster through Dymo's real filter, decode its commands (ESC B, D, L, f, G, E, SYN and run-length ETB lines for labels; ESC B, C, D, E and SYN for tape) and show the picture and the number of pieces. Without the driver, show the raster itself.
- Settings: printer for each side, darkness, and a shift in millimeters for each side.

## Server

Port 8420 by default, from `/etc/label-printer.conf`. Routes: catalog, status, preview, print, job, cancel, sim.png, designs, save, delete, settings, backup, restore, healthz. Every POST needs the header `X-Label-Printer: 1`, so other websites can't print. Set a strict content security policy. Refuse to print an empty design, and answer 409 for one that doesn't fit unless the person said to print anyway. Copies run from 1 to 99.

Saved designs are one JSON file each in the data folder, written safely. An optional backup folder gets one combined file on every save. Restore adds and updates but never deletes. The app never talks to Google Drive itself.

## The page

- The look: a deep green cutting mat (#2c6457, darker #24574c) with a faint white grid where each square is one inch at the label's own scale. The label lies on it in its real shape and stock color with a soft shadow, a thin dashed line around the print area, and the size underneath in inches and millimeters. Panels are warm paper (#f4f1ea, cards #fffdf8), text is near-black green (#1d2421), and Print is marigold (#efa91b). Pressed choices are solid mat green. Corners are 10 to 12 px, type is the system font, and buttons are at least 44 px tall. It follows the device's dark mode.
- The icon is a white label with two text lines and a marigold dot on mat green.
- Phone: title and printer status on top, the mat stuck to the top while scrolling, controls below, and a bar fixed at the bottom with copies, Save, Practice and Print. From 900 px wide: the mat fills the left, a 430 px panel sits on the right, and the bar runs along the bottom.
- Panel, in order: the label card with a drawn thumbnail and Change; Turn, length and top/middle/bottom; same or different for labels with several parts; a card for each text or code; buttons to add text, a QR code or a barcode.
- Text cards: the words, typeface, bold, italic, left/center/right, and Fit or Set size. When two or more texts use Fit, also Small, Normal and Big to weigh them against each other.
- The picker has tabs for Labels, D1 tape and Custom size, a search that understands numbers, names and sizes, tape width buttons, and thumbnails drawn from the catalog.
- Things on the label can be dragged, or moved half a millimeter with the arrow keys.
- Typing redraws within a moment, with one request at a time. Work in progress survives closing the page.
- Before printing on something different from last time, ask if it's loaded.

## Installer

`sudo bash install.sh` with `--port`, `--backup-dir` and `--no-printer`. It installs missing Ubuntu packages, picks a free port, runs the app as the person who used sudo, swaps versions in one step in `/opt/label-printer`, keeps data in `/var/lib/label-printer`, sets up a systemd service, checks that the app answers, adds the printers and prints the addresses. `add-printer.sh` finds `usb://DYMO/` devices, picks the driver with exactly that name, and makes `Dymo_Label` and `Dymo_Tape` with the abort-job error policy. `uninstall.sh` leaves saved labels alone. `pack.sh` builds the tar.gz from committed files. The scripts must work when run with `bash`, even without their execute bit.

## Proof it works

Send every catalog entry through Dymo's filter and compare each dot with the preview. Print through real CUPS queues that write to a file. Try hundreds of random designs for Fit. Read codes back with zbarimg. Send rubbish to every route. Click through the page. Install from the packed file on clean Ubuntu 24.04 and 26.04, update, print with no printer attached, and uninstall. Say plainly what hasn't been tried on a real printer.
