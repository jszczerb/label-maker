# Label Printer

Design labels in a web page and print them on a Dymo LabelWriter 450 Duo, from any computer or phone in the house. It runs on one Ubuntu computer with the printer plugged in, and keeps working when the internet is down.

![The page with a QR code on a shipping label](docs/page-label.png)

![On a phone: yellow tape, a round label and a jewelry tag](docs/page-phone.png)

*These pictures were drawn from the page's own code by a layout tool, so a browser may look slightly different.*

- **What you see is what prints.** The preview is the exact set of dots sent to the print head. Anything that won't fit turns red.
- **75 labels and 56 D1 tapes to pick from**, drawn in their real shapes: round, two across, four up, jewelry tags, long rolls. Or type in your own size.
- **Text, QR codes and barcodes** (Code 128, Code 39, EAN-13, UPC-A). Text grows to fill the label unless you set a size. Drag things to move them.
- **Saved labels**, shared by every device that opens the page.
- **A practice printer**, so you can try it all with no Dymo attached.

> **Not yet tried on a real printer.** Version 1.0 was tested by running labels through Dymo's own Linux driver and reading back the printer commands. Please open an issue with what you find on real hardware.

## Install

You need Ubuntu 24.04 or later. Download or clone this folder, then:

```
sudo bash install.sh
```

It installs CUPS, Dymo's driver and Pillow from Ubuntu, starts the app, looks for a Dymo on USB, and prints the address to open. The first install needs the internet; nothing after that does.

| Option | What it does |
|---|---|
| `--port 8420` | Use another port. Without this it takes 8420, or the next free one. |
| `--backup-dir /some/folder` | Also keep a copy of your saved labels in this folder. |
| `--no-printer` | Don't look for a printer now. |

If you plug the printer in later, run `sudo bash /opt/label-printer/app/add-printer.sh`. To remove the app, run `sudo bash /opt/label-printer/app/uninstall.sh`. Your saved labels are left in place.

The page has no password. Anyone on your network can print and change saved labels, so don't open its port to the internet.

## Other Dymo printers

The label side should suit other 300 dpi LabelWriters of the same width (400 and 450 series), since they use the same driver. It isn't made for the 4XL, the SE450, or the 550 series.

## Try it without installing

```
python3 -m labelprinter --port 8420 --data ./my-labels
```

You need Python 3.12 or later and Pillow 10 or later.

## How it's put together

| File | Job |
|---|---|
| `labelprinter/catalog.json` | Every label and tape: size, print area, shape |
| `labelprinter/media.py` | Turns a choice of label into exact geometry in dots |
| `labelprinter/layout.py` | Draws the design, for both the preview and the print |
| `labelprinter/codes.py`, `fonts.py` | Barcodes, QR codes, typefaces |
| `labelprinter/raster.py` | Packs the dots as CUPS raster |
| `labelprinter/printing.py` | Finds the printer, sends jobs, reports how they're going |
| `labelprinter/simulator.py` | Reads the driver's output back into a picture |
| `labelprinter/store.py`, `server.py` | Saved labels, and the web server (Python standard library) |
| `labelprinter/static/` | The page: plain HTML, CSS and JavaScript, no build step |

Run the tests with `tests/run.sh`. More detail is in [docs/GUIDE.md](docs/GUIDE.md), and the label list with its sources is in [docs/LABELS.md](docs/LABELS.md).

## License

MIT, see [LICENSE](LICENSE). Bundled fonts and the QR library keep their own licenses, listed in [THIRD-PARTY.md](THIRD-PARTY.md). Dymo, LabelWriter and D1 are trademarks of their owner, and this project isn't connected to Dymo.
